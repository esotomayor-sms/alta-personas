"""Registra en el repositorio el resultado del Gate 2 que corrió en CI.

Uso (desde la rama de la Feature, cuando terminó la corrida de `gate.yml` sobre HEAD):
    python -m scripts.sfgf.registrar_gate2 --feature FEAT-002            # busca la corrida de HEAD
    python -m scripts.sfgf.registrar_gate2 --feature FEAT-002 --run 123456
    python -m scripts.sfgf.registrar_gate2 --feature FEAT-002 --reporte ruta/validation-report.json

Toma el artefacto `gate-report` (necesita `gh`) o un reporte ya descargado, comprueba que sea de
esta Feature y de este código, y deja en el árbol, sin commitear:
- `feature-meta.yaml`: veredicto, intentos, commit evaluado, ruta del reporte y versión del
  Gatekeeper. APPROVED queda en `INDEPENDENT_VALIDATION` hasta que CI autentica el registro;
  REJECTED vuelve a `AGENT_BUILDING` o, al llegar a `--max-attempts`, a `BLOCKED`;
- una copia inmutable de `validation-report.json` (idéntica al artefacto) y de los anexos que
  vengan, bajo `gate2-history/attempt-NNN-<SHA>/` en la carpeta de la Feature;
- el mapa de Features regenerado.

Commiteá esos archivos y empujá: ese commit solo toca archivos de resultado, así que el CI no vuelve
a llamar al modelo y en su lugar lo verifica (`verificar_gate2`).

Un reporte solo vale si el commit que evaluó es ancestro de HEAD y todo lo posterior (incluido el
árbol sin commitear) toca únicamente archivos de resultado. Solo registra en `AGENT_BUILDING` o
`INDEPENDENT_VALIDATION`, y no registra dos veces el mismo commit.

Un reporte con `evaluation_classification: INFRASTRUCTURE_INCIDENT` (esquema 1.3: un auditor falló o
no cubrió lo obligatorio) no es una evaluación formal de la Feature: no se registra, no se archiva,
no cuenta un intento ni cambia el estado, así que nunca lleva a `BLOCKED`. Se vuelve a correr el
Gate 2 sobre el mismo commit. Como nada limita los incidentes, se cuentan los seguidos de ese
commit en los artefactos `gate-report-intento-N` (necesita `gh`): al llegar a `--max-incidentes` la
salida es 4 en vez de 3, y `gate.yml` ya no vuelve a llamar al modelo (`frenar_incidentes`).
Salida: 0 = registrado, 1 = no se puede registrar, 2 = error de uso, 3 = incidente de
infraestructura (nada registrado, volver a correr el Gate 2), 4 = incidentes seguidos hasta el
máximo (nada registrado; no reintentar: revisar el proveedor o hacer un commit nuevo).
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

from .gate2_registro import (
    MAX_INCIDENTES_POR_DEFECTO,
    GhNoDisponible,
    IncidenteDeInfraestructura,
    RegistroError,
    commit_actual,
    corridas_del_gate,
    descargar_artefacto,
    exigir_codigo_evaluado,
    leer_reporte,
    racha_de_incidentes,
)
from .gen_feature_map import MapaError, regenerar
from .helpers import find_spec, load_yaml, repo_root, write_yaml

_ESTADOS_ADMITIDOS = ("AGENT_BUILDING", "INDEPENDENT_VALIDATION")
_ARCHIVOS_REPORTE = ("validation-report.md", "reporte_qa.md")


def _copiar_archivo_regular(origen: Path, destino: Path) -> None:
    if origen.is_symlink():
        raise RegistroError(f"el artefacto contiene un enlace simbólico: {origen.name}")
    if not origen.is_file():
        raise RegistroError(f"el artefacto no contiene un archivo regular: {origen.name}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origen, destino)


def _copiar_anexos(origen: Path, destino: Path) -> None:
    if origen.is_symlink():
        raise RegistroError("`attachments` del artefacto no puede ser un enlace simbólico")
    if not origen.is_dir():
        raise RegistroError("`attachments` del artefacto no es un directorio")
    destino.mkdir()
    for archivo in sorted(origen.rglob("*")):
        if archivo.is_symlink():
            raise RegistroError("`attachments` contiene un enlace simbólico")
        relativo = archivo.relative_to(origen)
        destino_archivo = destino / relativo
        if archivo.is_dir():
            destino_archivo.mkdir()
        elif archivo.is_file():
            _copiar_archivo_regular(archivo, destino_archivo)
        else:
            raise RegistroError("`attachments` contiene un archivo que no es regular")


def _carpeta_del_reporte(args: argparse.Namespace, temporal: Path) -> Path:
    if args.reporte is not None:
        return Path(args.reporte).resolve().parent
    corrida = args.run
    if corrida is None:
        actual = commit_actual()
        corridas = corridas_del_gate(actual)
        if not corridas:
            raise RegistroError(
                f"no hay una corrida del Gate 2 para el commit {actual[:12]}: esperá a que termine "
                "el check de GitHub, o pasá --run <id> o --reporte <ruta>"
            )
        corrida = corridas[0]
    return descargar_artefacto(corrida, temporal)


def _estado_nuevo(veredicto: str, intentos: int, maximo: int) -> str:
    if veredicto == "APPROVED":
        return "INDEPENDENT_VALIDATION"
    return "BLOCKED" if intentos >= maximo else "AGENT_BUILDING"


def _registrar(args: argparse.Namespace, spec: Path) -> None:
    feature = args.feature
    with tempfile.TemporaryDirectory(prefix="sfgf-gate2-") as tmp:
        if args.reporte is not None:
            origen = Path(args.reporte)
        else:
            carpeta = _carpeta_del_reporte(args, Path(tmp))
            origen = carpeta / "validation-report.json"
        try:
            contenido = origen.read_bytes()
        except OSError as exc:
            raise RegistroError(f"no se pudo leer el reporte {origen}: {exc.strerror}") from exc
        reporte = leer_reporte(contenido, feature)
        evaluado = str(reporte["evaluated_commit"])

        meta_path = spec / "feature-meta.yaml"
        meta = load_yaml(meta_path)
        lifecycle: dict[str, Any] = meta.setdefault("lifecycle", {})
        bloque: dict[str, Any] = lifecycle.setdefault("gate_2_antigravity_validation", {})
        if bloque.get("last_evaluated_commit") == evaluado:
            raise RegistroError(
                f"el resultado del commit {evaluado[:12]} ya está registrado: un mismo commit no "
                "cuenta dos intentos"
            )
        estado = lifecycle.get("status")
        if estado not in _ESTADOS_ADMITIDOS:
            raise RegistroError(
                f"{feature} está en {estado}: el resultado del Gate 2 se registra en "
                + " o ".join(_ESTADOS_ADMITIDOS)
            )
        exigir_codigo_evaluado(evaluado, spec, feature)

        intentos = int(bloque.get("attempts") or 0) + 1
        veredicto = str(reporte["verdict"])
        lifecycle["status"] = _estado_nuevo(veredicto, intentos, args.max_attempts)
        historial = spec / "gate2-history" / f"attempt-{intentos:03d}-{evaluado}"
        if historial.exists():
            raise RegistroError(
                f"el historial {historial.relative_to(spec)} ya existe: "
                "un intento no se sobrescribe"
            )
        # Copiar primero a un directorio temporal evita dejar un archivo parcial en una ruta de
        # historial inmutable si un reporte o anexo no se puede leer durante el archivado. Solo
        # los reportes conocidos y el subárbol de anexos sin enlaces simbólicos se archivan.
        with tempfile.TemporaryDirectory(prefix=".gate2-", dir=spec) as temporal_archivo:
            staging = Path(temporal_archivo) / "report"
            staging.mkdir()
            _copiar_archivo_regular(origen, staging / "validation-report.json")
            for nombre in _ARCHIVOS_REPORTE:
                reporte_adicional = origen.parent / nombre
                if reporte_adicional.exists() or reporte_adicional.is_symlink():
                    _copiar_archivo_regular(reporte_adicional, staging / nombre)
            anexos = origen.parent / "attachments"
            if anexos.exists() or anexos.is_symlink():
                _copiar_anexos(anexos, staging / "attachments")
            (spec / "gate2-history").mkdir(parents=True, exist_ok=True)
            if historial.exists():
                raise RegistroError(
                    f"el historial {historial.relative_to(spec)} ya existe: "
                    "un intento no se sobrescribe"
                )
            staging.rename(historial)
        relativa = (historial / "validation-report.json").relative_to(repo_root()).as_posix()
        bloque.update(
            verdict=veredicto,
            attempts=intentos,
            last_evaluated_commit=evaluado,
            last_report_path=relativa,
            gatekeeper_version=str(reporte.get("gatekeeper_version", "")),
        )
        if veredicto == "APPROVED":
            meta.setdefault("telemetry", {})["completed_validation_at"] = reporte["timestamp"]
        write_yaml(meta_path, meta)
        print(
            f"[gate2] {feature}: intento {intentos} registrado ({veredicto}, commit "
            f"{evaluado[:12]}); estado {lifecycle['status']}"
        )


def _informar_incidente(args: argparse.Namespace, incidente: IncidenteDeInfraestructura) -> int:
    """Imprime el incidente y decide entre 3 (reintentar) y 4 (ya son demasiados seguidos)."""
    print(f"[gate2] {args.feature}: {incidente}", file=sys.stderr)
    maximo = args.max_incidentes
    if maximo <= 0 or not incidente.commit:
        return 3
    try:
        racha = racha_de_incidentes(incidente.commit, args.feature, maximo)
    except RegistroError as exc:  # sin `gh` o sin red: el recuento es un extra, no un requisito
        print(f"[gate2] no se pudieron contar los incidentes seguidos: {exc}", file=sys.stderr)
        return 3
    if racha.incidentes >= maximo:
        print(
            f"[gate2] {racha.incidentes} incidentes de infraestructura seguidos sobre este commit "
            f"(máximo {maximo}): no parece transitorio. No reintentes: el CI ya no llamará al "
            "modelo. Revisá el proveedor y los reportes `gate-report-intento-N` de la corrida, o "
            "hacé un commit nuevo.",
            file=sys.stderr,
        )
        return 4
    if racha.incidentes:
        print(
            f"[gate2] incidente {racha.incidentes} de {maximo} seguidos sobre este commit",
            file=sys.stderr,
        )
    return 3


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    parser.add_argument("--reporte", help="validation-report.json ya descargado")
    parser.add_argument("--run", type=int, help="identificador de la corrida de gate.yml")
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument(
        "--max-incidentes",
        type=int,
        default=MAX_INCIDENTES_POR_DEFECTO,
        help="incidentes seguidos a partir de los cuales la salida es 4; 0 no los cuenta",
    )
    args = parser.parse_args()
    if args.reporte is not None and args.run is not None:
        parser.error("--reporte y --run son excluyentes")
    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    try:
        _registrar(args, spec)
    except GhNoDisponible as exc:
        print(
            f"error: {exc}; instalalo o pasá --reporte con el reporte descargado", file=sys.stderr
        )
        return 1
    except IncidenteDeInfraestructura as exc:
        return _informar_incidente(args, exc)
    except RegistroError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    try:
        regenerar()
    except MapaError as exc:
        print(
            f"error: el resultado quedó registrado pero el mapa no se regeneró: {exc}",
            file=sys.stderr,
        )
        return 1
    print("Siguiente paso: commitear esos archivos y empujar; el CI verifica el registro.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
