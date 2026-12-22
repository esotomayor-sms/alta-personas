"""Piezas comunes de `registrar_gate2`, `verificar_gate2` y `gate_scope`.

El Gatekeeper corre en un runner efímero: su reporte vive solo como artefacto `gate-report` de la
corrida de `gate.yml`. Persistir el resultado es registrarlo en `feature-meta.yaml` y copiar el
reporte a la carpeta de la Feature, en un commit que solo toca **archivos de resultado**. Un reporte
vale para el código de HEAD si el commit que evaluó es ancestro de HEAD y lo posterior toca
únicamente esos archivos.

Todo falla cerrado: ante la duda, el resultado no vale y el Gate 2 vuelve a correr.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .helpers import find_spec, load_yaml, repo_root

ARTEFACTO = "gate-report"
# Copia de cada intento de `gate.yml`, sin overwrite: la evidencia de los incidentes seguidos.
PREFIJO_INTENTO = "gate-report-intento-"
# Incidentes seguidos sobre un mismo commit a partir de los cuales ya no conviene reintentar.
MAX_INCIDENTES_POR_DEFECTO = 3
WORKFLOW = "gate.yml"
ARCHIVOS_DEL_REPORTE = ("validation-report.json",)
# 1.2: sin clasificación (un auditor caído figura como un REJECTED más). 1.3: el Gatekeeper separa
# la evaluación formal de un incidente de infraestructura con `evaluation_classification`.
ESQUEMAS_ADMITIDOS = frozenset({"1.2", "1.3"})
ESQUEMAS_CON_CLASIFICACION = frozenset({"1.3"})
FORMAL = "FORMAL_EVALUATION"
INCIDENTE = "INFRASTRUCTURE_INCIDENT"
CLASIFICACIONES = (FORMAL, INCIDENTE)
VEREDICTOS = ("APPROVED", "REJECTED")
_OBLIGATORIOS = ("schema_version", "feature_id", "evaluated_commit", "timestamp", "mode", "verdict")
_MAX_CORRIDAS = "30"
_MAX_MOSTRADOS = 8


class RegistroError(Exception):
    """El resultado del Gate 2 no se puede registrar ni verificar."""


class IncidenteDeInfraestructura(RegistroError):
    """El reporte es un incidente de infraestructura: no es una evaluación formal de la Feature.

    Un auditor obligatorio falló o no cubrió lo que debía. El reporte queda `REJECTED` con su
    evidencia, pero no se registra ni cuenta un intento: el Gate 2 tiene que volver a correr.
    `commit` es el commit que evaluó el reporte.
    """

    def __init__(self, mensaje: str, commit: str = "") -> None:
        super().__init__(mensaje)
        self.commit = commit


class GhNoDisponible(RegistroError):
    """No hay `gh` en el PATH."""


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=repo_root(), capture_output=True, text=True, check=False
    )


def commit_actual() -> str:
    proc = _git("rev-parse", "HEAD")
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RegistroError("no se pudo determinar HEAD (¿es un repositorio git con commits?)")
    return proc.stdout.strip()


def existe_commit(sha: str) -> bool:
    return bool(sha) and _git("cat-file", "-e", f"{sha}^{{commit}}").returncode == 0


def es_ancestro(sha: str, hasta: str = "HEAD") -> bool:
    return _git("merge-base", "--is-ancestor", sha, hasta).returncode == 0


def archivos_de_resultado(spec: Path, feature_id: str) -> set[str]:
    """Rutas (relativas a la raíz) que registrar un resultado puede tocar."""
    carpeta = spec.relative_to(repo_root()).as_posix()
    return {
        f"{carpeta}/feature-meta.yaml",
        ".kiro/specs/_feature-map.md",
        f".kiro/progress/{feature_id}.md",
    }


def _rutas(salida: str) -> set[str]:
    """Rutas de `git diff -z --name-only`."""
    return {entrada for entrada in salida.split("\0") if entrada}


def rama_base() -> str | None:
    """La rama base de los PR (`[tool.sfgf] rama_base`, por defecto `main`), como referencia de git.

    Prefiere `origin/<rama>` (lo que trae el CI con `fetch-depth: 0`) y si no, la rama local.
    `None` si no existe ninguna: entonces ningún cambio se acepta como «de la base».
    """
    from .config import ConfigError, leer_config

    try:
        rama = leer_config().get("rama_base", "main")
    except ConfigError:
        rama = "main"
    for ref in (f"origin/{rama}", rama):
        if _git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").returncode == 0:
            return ref
    return None


def _blob(rev: str, ruta: str) -> str | None:
    proc = _git("rev-parse", "--verify", "--quiet", f"{rev}:{ruta}")
    return proc.stdout.strip() if proc.returncode == 0 else None


def _vienen_de_la_base(evaluado: str, rutas: set[str], hasta: str = "HEAD") -> set[str]:
    """Rutas cuyo cambio posterior al commit evaluado vino entero de la rama base.

    Una ruta es «de la base» si la Feature no la tocó hasta el commit evaluado (su contenido ahí es
    el del punto de partida común con la base) y en HEAD tiene exactamente el contenido de la base.
    Es lo que trae actualizar la rama con `main` (por ejemplo, el `CHANGELOG.md` de release-please).
    Si la Feature y la base tocaron la misma ruta, no lo es: esa combinación no se evaluó.
    """
    base = rama_base()
    if base is None or not rutas:
        return set()
    # Sobre la base misma (HEAD ya está en ella) todo coincidiría con la base: ahí no hay excepción.
    if _git("merge-base", "--is-ancestor", hasta, base).returncode == 0:
        return set()
    proc = _git("merge-base", evaluado, base)
    if proc.returncode != 0 or not proc.stdout.strip():
        return set()
    comun = proc.stdout.strip()
    return {
        ruta
        for ruta in rutas
        if _blob(hasta, ruta) == _blob(base, ruta) and _blob(evaluado, ruta) == _blob(comun, ruta)
    }


def cambios_fuera_del_resultado(
    evaluado: str, spec: Path, permitidos: set[str], hasta: str | None = None
) -> list[str]:
    """Cambios rastreados posteriores al commit evaluado que no son de resultado ni de la base."""
    # `hasta`: un commit concreto (el HEAD que se mostró en el Gate 3). Sin él, HEAD y el árbol.
    diff = _git("diff", "-z", "--name-only", evaluado, hasta or "HEAD")
    if diff.returncode != 0:
        raise RegistroError(f"git diff contra {evaluado[:12]} falló: {diff.stderr.strip()[:200]}")
    arbol = _git("diff", "-z", "--name-only", "HEAD") if hasta is None else None
    if arbol is not None and arbol.returncode != 0:
        raise RegistroError(f"git diff contra HEAD falló: {arbol.stderr.strip()[:200]}")
    historial = f"{spec.relative_to(repo_root()).as_posix()}/gate2-history/"

    def _ajena(ruta: str) -> bool:
        return (
            ruta not in permitidos
            and not ruta.startswith(historial)
            and not ruta.startswith("docs/showcase/")
        )

    sin_commitear = {r for r in _rutas(arbol.stdout) if _ajena(r)} if arbol is not None else set()
    commiteados = {r for r in _rutas(diff.stdout) if _ajena(r)} - sin_commitear
    # Lo que no está commiteado nunca se ampara en la base.
    de_la_base = _vienen_de_la_base(evaluado, commiteados, hasta or "HEAD")
    return sorted(sin_commitear | (commiteados - de_la_base))


def exigir_codigo_evaluado(
    evaluado: str, spec: Path, feature_id: str, hasta: str | None = None
) -> None:
    """El reporte vale para el código: commit existente, ancestro y el resto, resultado.

    Sin `hasta` revisa HEAD y el árbol de trabajo; con `hasta` (un commit), ese commit.
    """
    destino = hasta or "HEAD"
    if hasta is not None and not existe_commit(hasta):
        raise RegistroError(f"el commit {hasta[:12]} no existe en este repositorio")
    if not existe_commit(evaluado):
        raise RegistroError(
            f"el commit evaluado {evaluado[:12]} no existe en este repositorio "
            "(¿se clonó el historial completo?)"
        )
    if not es_ancestro(evaluado, destino):
        raise RegistroError(
            f"el commit evaluado {evaluado[:12]} no es ancestro de {destino[:12]}: "
            "el reporte es de otro código"
        )
    ajenos = cambios_fuera_del_resultado(
        evaluado, spec, archivos_de_resultado(spec, feature_id), hasta
    )
    if ajenos:
        lista = ", ".join(ajenos[:_MAX_MOSTRADOS]) + (
            f" (+{len(ajenos) - _MAX_MOSTRADOS} más)" if len(ajenos) > _MAX_MOSTRADOS else ""
        )
        raise RegistroError(
            f"hay cambios posteriores al commit evaluado {evaluado[:12]} que no son de resultado "
            f"({lista}): el reporte no vale para este código; el Gate 2 tiene que volver a correr"
        )


def leer_reporte(contenido: bytes, feature_id: str) -> dict[str, Any]:
    """Valida lo mínimo para registrar: un reporte del Gate 2 completo de esta Feature."""
    try:
        datos = json.loads(contenido)
    except (ValueError, UnicodeDecodeError) as exc:
        raise RegistroError(f"el reporte no es un JSON válido ({type(exc).__name__})") from exc
    if not isinstance(datos, dict):
        raise RegistroError("el reporte no es un objeto JSON")
    for campo in _OBLIGATORIOS:
        if campo not in datos:
            raise RegistroError(f"al reporte le falta el campo obligatorio `{campo}`")
        if not isinstance(datos[campo], str) or not datos[campo]:
            raise RegistroError(f"el campo `{campo}` del reporte no es un texto")
    if datos["schema_version"] not in ESQUEMAS_ADMITIDOS:
        raise RegistroError(
            f"el esquema {datos['schema_version']} del reporte no es soportado por este tooling "
            f"(admite {', '.join(sorted(ESQUEMAS_ADMITIDOS))}): "
            "actualizá el tooling o el Gatekeeper"
        )
    if datos["mode"] != "full":
        raise RegistroError(
            f"el reporte es del modo `{datos['mode']}`: "
            "solo el Gate 2 completo (`full`) se registra"
        )
    if datos["verdict"] not in VEREDICTOS:
        raise RegistroError(f"el veredicto `{datos['verdict']}` no es {' ni '.join(VEREDICTOS)}")
    if datos["feature_id"] != feature_id:
        raise RegistroError(
            f"el reporte es de {datos['feature_id']}, no de {feature_id}: no se registra"
        )
    _exigir_evaluacion_formal(datos)
    return datos


def _exigir_evaluacion_formal(datos: dict[str, Any]) -> None:
    """Un incidente de infraestructura no se registra. Un esquema 1.2 no distingue y vale formal."""
    if datos["schema_version"] not in ESQUEMAS_CON_CLASIFICACION:
        return
    clasificacion = datos.get("evaluation_classification")
    if clasificacion not in CLASIFICACIONES:
        raise RegistroError(
            f"el reporte {datos['schema_version']} no trae una `evaluation_classification` válida "
            f"({' o '.join(CLASIFICACIONES)}): no se puede saber si es una evaluación formal"
        )
    if clasificacion != INCIDENTE:
        return
    if datos["verdict"] == "APPROVED":
        raise RegistroError(
            f"el reporte es un {INCIDENTE} y dice APPROVED: es incoherente, un incidente es "
            "siempre REJECTED. No se registra"
        )
    raise IncidenteDeInfraestructura(
        f"el reporte del commit {str(datos['evaluated_commit'])[:12]} es un {INCIDENTE}: un "
        "auditor falló o no cubrió lo obligatorio. No es una evaluación formal de la Feature, no "
        "se registra ni cuenta un intento. Volvé a correr el Gate 2 sobre el mismo commit "
        "(re-run del job de gate.yml)",
        commit=str(datos["evaluated_commit"]),
    )


def validar_reporte_gate2_aprobado(
    spec: Path, lifecycle: dict[str, Any], feature_id: str, *, exigir_codigo: bool = True
) -> Path:
    """Devuelve el reporte Gate 2 aprobado, regular y archivado para una Feature.

    Esta comprobación local no sustituye `verificar_gate2`, que coteja el archivo con el artefacto
    de CI. Protege los límites posteriores (Gate 3 y release) de metadatos o rutas incompletas.

    `exigir_codigo=False` verifica solo la evidencia (reporte regular, coherente y atestado por CI),
    no que HEAD siga siendo el código evaluado: es lo que corresponde a una Feature ya `RELEASED`,
    que vive en `main` mientras `main` sigue cambiando.
    """
    bloque = lifecycle.get("gate_2_antigravity_validation") or {}
    evaluado = str(bloque.get("last_evaluated_commit") or "")
    intentos = bloque.get("attempts")
    ruta_guardada = str(bloque.get("last_report_path") or "")
    if bloque.get("verdict") != "APPROVED" or not evaluado or not isinstance(intentos, int):
        raise RegistroError("el bloque Gate 2 no registra un APPROVED completo")
    if intentos < 1 or not ruta_guardada:
        raise RegistroError("faltan el intento o la ruta del reporte Gate 2")
    raiz = repo_root()
    esperado = (
        spec / "gate2-history" / f"attempt-{intentos:03d}-{evaluado}" / "validation-report.json"
    )
    try:
        relativa_esperada = esperado.relative_to(raiz).as_posix()
    except ValueError as exc:
        raise RegistroError("la spec Gate 2 no está dentro del repositorio") from exc
    if ruta_guardada != relativa_esperada:
        raise RegistroError("la ruta Gate 2 no apunta al reporte registrado para el intento")
    reporte = raiz / ruta_guardada
    if reporte.is_symlink() or not reporte.is_file():
        raise RegistroError("el reporte Gate 2 registrado no es un archivo regular")
    datos = leer_reporte(reporte.read_bytes(), feature_id)
    if datos["evaluated_commit"] != evaluado or datos["verdict"] != "APPROVED":
        raise RegistroError("el reporte Gate 2 no coincide con el registro APPROVED")
    if exigir_codigo:
        exigir_codigo_evaluado(evaluado, spec, feature_id)
    verificacion_ci_gate2_exitosa(reporte)
    return reporte


def verificacion_ci_gate2_exitosa(reporte: Path) -> None:
    """Exige una corrida CI exitosa que haya ejecutado la verificación del registro.

    La atestación vive en GitHub Actions, no en metadatos editables del repositorio. El reporte
    debe ser idéntico al que el paso de CI verificó, y la corrida debe seguir siendo ancestro de
    HEAD; `exigir_codigo_evaluado` ya limita los cambios posteriores a evidencia de resultados.
    """
    try:
        relativa = reporte.relative_to(repo_root()).as_posix()
    except ValueError as exc:
        raise RegistroError("el reporte Gate 2 no está dentro del repositorio") from exc
    try:
        corridas = json.loads(
            _gh(
                "run",
                "list",
                "--workflow",
                WORKFLOW,
                "--json",
                "databaseId,headSha,status,conclusion",
                "--limit",
                _MAX_CORRIDAS,
            )
        )
    except ValueError as exc:
        raise RegistroError("`gh run list` devolvió algo que no se entiende") from exc
    if not isinstance(corridas, list):
        raise RegistroError("`gh run list` devolvió algo que no se entiende")
    for corrida in corridas:
        if not isinstance(corrida, dict):
            continue
        run_id, head = corrida.get("databaseId"), str(corrida.get("headSha") or "")
        if (
            not isinstance(run_id, int)
            or corrida.get("status") != "completed"
            or corrida.get("conclusion") != "success"
            or not existe_commit(head)
            or not es_ancestro(head)
        ):
            continue
        if _git("diff", "--quiet", head, "HEAD", "--", relativa).returncode != 0:
            continue
        try:
            detalle = json.loads(_gh("run", "view", str(run_id), "--json", "jobs"))
        except ValueError:
            continue
        trabajos = detalle.get("jobs") if isinstance(detalle, dict) else None
        if not isinstance(trabajos, list):
            continue
        for trabajo in trabajos:
            if not isinstance(trabajo, dict):
                continue
            pasos = trabajo.get("steps")
            if not isinstance(pasos, list):
                continue
            if any(
                isinstance(paso, dict)
                and paso.get("name") == "Verificar el resultado registrado"
                and paso.get("conclusion") == "success"
                for paso in pasos
            ):
                return
    raise RegistroError(
        "no hay una verificación CI exitosa del registro Gate 2 para el reporte actual"
    )


def bloque_del_gate_2(feature_id: str) -> tuple[Path, dict[str, Any], dict[str, Any]]:
    """Carpeta de la spec, el `lifecycle` y el bloque del Gate 2 de una Feature."""
    spec = find_spec(feature_id)
    if spec is None:
        raise RegistroError(f"no existe la spec de {feature_id}")
    lifecycle = load_yaml(spec / "feature-meta.yaml").get("lifecycle") or {}
    bloque = lifecycle.get("gate_2_antigravity_validation") or {}
    return spec, lifecycle, bloque


def resultado_registrado(feature_id: str) -> bool:
    """¿HEAD solo agrega a un commit evaluado un resultado ya registrado? No lanza nunca."""
    try:
        spec, _, bloque = bloque_del_gate_2(feature_id)
        evaluado = str(bloque.get("last_evaluated_commit") or "")
        if bloque.get("verdict") not in VEREDICTOS or not evaluado:
            return False
        if evaluado == commit_actual():
            return False
        exigir_codigo_evaluado(evaluado, spec, feature_id)
    except RegistroError:
        return False
    return True


def _gh(*args: str) -> str:
    gh = shutil.which("gh")
    if gh is None:
        raise GhNoDisponible("no se encontró `gh` (GitHub CLI) en el PATH")
    proc = subprocess.run([gh, *args], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RegistroError(f"`gh {' '.join(args[:2])}` falló: {proc.stderr.strip()[:300]}")
    return proc.stdout


def corridas_del_gate(commit: str) -> list[int]:
    """Identificadores de las corridas de `gate.yml` sobre un commit (la más reciente primero)."""
    salida = _gh(
        "run", "list", "--workflow", WORKFLOW, "--commit", commit,
        "--json", "databaseId", "--limit", _MAX_CORRIDAS,
    )  # fmt: skip
    try:
        return [int(c["databaseId"]) for c in json.loads(salida)]
    except (ValueError, KeyError, TypeError) as exc:
        raise RegistroError("`gh run list` devolvió algo que no se entiende") from exc


def descargar_artefacto(corrida: int, destino: Path, nombre: str = ARTEFACTO) -> Path:
    """Baja un artefacto de reporte de una corrida (por defecto `gate-report`)."""
    try:
        _gh("run", "download", str(corrida), "-n", nombre, "-D", str(destino))
    except GhNoDisponible:
        raise
    except RegistroError as exc:
        raise RegistroError(
            f"no se pudo bajar el artefacto {nombre} de la corrida {corrida}: {exc}"
        ) from exc
    if not (destino / "validation-report.json").is_file():
        raise RegistroError(
            f"el artefacto {nombre} de la corrida {corrida} no trae validation-report.json"
        )
    return destino


@dataclass(frozen=True)
class Racha:
    """Incidentes de infraestructura seguidos sobre un commit, y por qué terminó el conteo."""

    incidentes: int
    corte: str = ""  # vacío: llegó al máximo, o el siguiente es una evaluación formal o no hay más


def intentos_de_la_corrida(corrida: int) -> list[int]:
    """Números de los intentos de una corrida que conservan su `gate-report-intento-N`."""
    salida = _gh("api", f"repos/{{owner}}/{{repo}}/actions/runs/{corrida}/artifacts?per_page=100")
    try:
        nombres = [str(a["name"]) for a in json.loads(salida)["artifacts"] if not a.get("expired")]
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise RegistroError("`gh api` devolvió una lista de artefactos que no se entiende") from exc
    numeros = {
        int(n[len(PREFIJO_INTENTO) :])
        for n in nombres
        if n.startswith(PREFIJO_INTENTO) and n[len(PREFIJO_INTENTO) :].isdigit()
    }
    return sorted(numeros)


def _es_incidente(corrida: int, intento: int, feature_id: str) -> tuple[bool, str]:
    """¿El reporte de ese intento es un incidente? Si no se puede leer, devuelve el motivo."""
    with tempfile.TemporaryDirectory(prefix="sfgf-incidente-") as tmp:
        try:
            carpeta = descargar_artefacto(corrida, Path(tmp), f"{PREFIJO_INTENTO}{intento}")
            leer_reporte((carpeta / "validation-report.json").read_bytes(), feature_id)
        except IncidenteDeInfraestructura:
            return True, ""
        except (RegistroError, OSError) as exc:
            return (
                False,
                f"no se pudo leer el reporte del intento {intento} de la corrida {corrida}: {exc}",
            )
    return False, ""


def racha_de_incidentes(commit: str, feature_id: str, maximo: int) -> Racha:
    """Cuenta los incidentes seguidos más recientes de un commit, sin pasar de `maximo`.

    Recorre las corridas del commit (la más reciente primero) y, en cada una, los reportes por
    intento (el más reciente primero). Se corta en el primer reporte que no sea un incidente (una
    evaluación formal, o uno que no se puede leer) y ante un hueco: si falta el reporte de un
    intento (caducó o la corrida murió antes de subirlo), no se cuenta a través de él. Cuenta de
    menos antes que de más: el freno no tiene que bloquear una corrida legítima.
    """
    incidentes = 0
    for corrida in corridas_del_gate(commit):
        intentos = intentos_de_la_corrida(corrida)
        esperado = intentos[-1] if intentos else 0
        for intento in reversed(intentos):
            if intento != esperado:
                return Racha(
                    incidentes, f"falta el reporte del intento {esperado} de la corrida {corrida}"
                )
            esperado -= 1
            es_incidente, motivo = _es_incidente(corrida, intento, feature_id)
            if not es_incidente:
                return Racha(incidentes, motivo)
            incidentes += 1
            if incidentes >= maximo:
                return Racha(incidentes)
        if esperado > 0:  # el primer intento (o más) de esa corrida ya no está
            return Racha(
                incidentes, f"falta el reporte del intento {esperado} de la corrida {corrida}"
            )
    return Racha(incidentes)
