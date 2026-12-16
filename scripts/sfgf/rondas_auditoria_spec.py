"""Registro de las rondas de la auditoría spec-only (opcional) y preparación de la siguiente.

Una auditoría que vuelve a recorrer todo el contrato en cada ronda, sin memoria, repite los mismos
hallazgos y no converge. Este registro (`auditoria-spec-rondas.yaml`, junto a `requirements.md`)
guarda qué se encontró en cada ronda y qué se decidió con cada hallazgo:

- `CORREGIDO`: se cambió el contrato; la ronda siguiente solo verifica que la corrección quedó bien.
- `ACEPTADO` o `FALSO_POSITIVO`: decidió una persona, con motivo; la ronda siguiente no lo
  reabre sin evidencia nueva.
- `ABIERTO`: sin decidir. No se prepara otra ronda con hallazgos abiertos.

La ronda 1 es **ciega** y completa (conserva la independencia del auditor). Desde la ronda 2 la
ronda es de **verificación**: recibe `rondas-previas.md` con lo decidido y las cláusulas y
propiedades que cambiaron desde la ronda anterior, y audita solo eso. La última puede ser una ronda
de **cierre**: lleva todo el historial y el diff acumulado desde la ronda 1, comprueba que las
correcciones siguen vigentes y que los cambios de rondas distintas no chocan, y termina con un
veredicto (`CERRADA` o `CON_RESERVAS`).

Uso:
    python -m scripts.sfgf.rondas_auditoria_spec estado   --feature FEAT-002
    python -m scripts.sfgf.rondas_auditoria_spec validar  --feature FEAT-002
    python -m scripts.sfgf.rondas_auditoria_spec preparar --feature FEAT-002 --destino <clean-room>
    python -m scripts.sfgf.rondas_auditoria_spec preparar --feature FEAT-002 \\
        --destino <clean-room> --cierre

`estado` recomienda qué hacer (ronda ciega, verificación, firmar). El tope de `MAX_RONDAS` rondas es
una recomendación: la auditoría es opcional y nada de esto bloquea `sign_gate1`.
Salida: 0 = ok, 1 = registro inválido, hallazgos abiertos o Feature inexistente.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import yaml

from .auditoria_spec import contenido_en_commit
from .contrato import Contrato, sin_formato
from .gate2_registro import existe_commit
from .helpers import find_spec

ARCHIVO = "auditoria-spec-rondas.yaml"
PREVIAS = "rondas-previas.md"
MAX_RONDAS = 3
SCHEMA = "1.0"
TIPOS = ("ciega", "verificacion", "cierre")
VEREDICTOS = ("CERRADA", "CON_RESERVAS")
SEVERIDADES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
BLOQUEANTES = {"CRITICAL", "HIGH"}
DISPOSICIONES = ("ABIERTO", "CORREGIDO", "ACEPTADO", "FALSO_POSITIVO")
_ID = re.compile(r"^R(\d+)-(\d{2,})$")
_MAX_TEXTO = 600


class RondasError(Exception):
    """El registro de rondas no se puede usar."""


def cargar(spec: Path) -> dict[str, Any] | None:
    """El registro de la Feature, o `None` si todavía no hay ninguno."""
    ruta = spec / ARCHIVO
    if not ruta.is_file():
        return None
    try:
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise RondasError(f"{ARCHIVO} no se puede leer: {exc}") from exc
    if not isinstance(datos, dict):
        raise RondasError(f"{ARCHIVO} tiene que ser un mapa YAML")
    return datos


def _texto(d: dict[str, Any], campo: str) -> str:
    valor = d.get(campo)
    return valor.strip() if isinstance(valor, str) else ""


def errores(registro: dict[str, Any], feature: str, *, comprobar_commits: bool = True) -> list[str]:
    """Todo lo que está mal en el registro, o una lista vacía si se puede usar."""
    fallas: list[str] = []
    if registro.get("schema_version") != SCHEMA:
        fallas.append(f"schema_version tiene que ser {SCHEMA!r}")
    if registro.get("feature_id") != feature:
        fallas.append(f"feature_id tiene que ser {feature}")
    rondas = registro.get("rounds")
    if not isinstance(rondas, list):
        return [*fallas, "rounds tiene que ser una lista"]
    vistos: set[str] = set()
    for posicion, ronda in enumerate(rondas, 1):
        if not isinstance(ronda, dict):
            fallas.append(f"la ronda {posicion} tiene que ser un mapa")
            continue
        if ronda.get("round") != posicion:
            fallas.append(
                f"las rondas se numeran 1, 2, 3…: la {posicion} dice {ronda.get('round')}"
            )
        tipo = ronda.get("kind")
        if tipo not in TIPOS or (posicion == 1 and tipo != "ciega"):
            fallas.append(f"ronda {posicion}: kind {tipo!r} inválido (la primera es `ciega`)")
        fallas.extend(_errores_de_cierre(ronda, tipo, posicion, len(rondas)))
        commit = _texto(ronda, "contract_commit")
        if not commit:
            fallas.append(f"ronda {posicion}: falta contract_commit")
        elif comprobar_commits and not existe_commit(commit):
            fallas.append(f"ronda {posicion}: el commit {commit} no existe en este repositorio")
        hallazgos = ronda.get("findings")
        if not isinstance(hallazgos, list):
            fallas.append(f"ronda {posicion}: findings tiene que ser una lista")
            continue
        for h in hallazgos:
            fallas.extend(_errores_de_hallazgo(h, posicion, vistos))
    return fallas


def _errores_de_cierre(ronda: dict[str, Any], tipo: object, posicion: int, total: int) -> list[str]:
    """La ronda de cierre es la última, viene después de al menos una ronda y trae su veredicto."""
    veredicto = ronda.get("verdict")
    if tipo != "cierre":
        return [f"ronda {posicion}: verdict solo va en la ronda de cierre"] if veredicto else []
    fallas: list[str] = []
    if posicion < 2 or posicion != total:
        fallas.append(f"ronda {posicion}: el cierre es la última ronda y no puede ser la primera")
    if veredicto not in VEREDICTOS:
        fallas.append(f"ronda {posicion}: verdict tiene que ser {' o '.join(VEREDICTOS)}")
        return fallas
    graves = [
        h
        for h in ronda.get("findings") or []
        if isinstance(h, dict) and h.get("severity") in BLOQUEANTES
    ]
    if veredicto == "CERRADA" and graves:
        fallas.append(f"ronda {posicion}: CERRADA no admite hallazgos CRITICAL ni HIGH")
    if veredicto == "CON_RESERVAS" and not graves:
        fallas.append(f"ronda {posicion}: CON_RESERVAS exige al menos un CRITICAL o HIGH")
    return fallas


def _errores_de_hallazgo(h: object, ronda: int, vistos: set[str]) -> list[str]:
    if not isinstance(h, dict):
        return [f"ronda {ronda}: cada hallazgo tiene que ser un mapa"]
    ident = _texto(h, "id")
    nombre = ident or "(sin id)"
    fallas: list[str] = []
    coincide = _ID.match(ident)
    if not coincide or int(coincide.group(1)) != ronda:
        fallas.append(f"{nombre}: el id tiene que ser R{ronda}-NN")
    if ident in vistos:
        fallas.append(f"{nombre}: id repetido")
    vistos.add(ident)
    if h.get("severity") not in SEVERIDADES:
        fallas.append(f"{nombre}: severity tiene que ser {', '.join(SEVERIDADES)}")
    for campo in ("clause", "summary"):
        valor = _texto(h, campo)
        if not valor or len(valor) > _MAX_TEXTO or "\n" in valor:
            fallas.append(f"{nombre}: {campo} es obligatorio, de una línea y hasta {_MAX_TEXTO}")
    disposicion = h.get("disposition")
    if disposicion not in DISPOSICIONES:
        fallas.append(f"{nombre}: disposition tiene que ser {', '.join(DISPOSICIONES)}")
    elif disposicion == "CORREGIDO" and not _texto(h, "reason"):
        fallas.append(f"{nombre}: CORREGIDO exige reason (qué cambió en el contrato)")
    elif disposicion in {"ACEPTADO", "FALSO_POSITIVO"}:
        if not _texto(h, "reason") or not _texto(h, "decided_by"):
            fallas.append(f"{nombre}: {disposicion} exige reason y decided_by (una persona)")
    return fallas


def _todos(registro: dict[str, Any]) -> list[dict[str, Any]]:
    return [h for r in registro.get("rounds") or [] for h in r.get("findings") or []]


def recomendacion(registro: dict[str, Any] | None) -> str:
    """Qué hacer ahora: la ronda que sigue, o que ya no hace falta otra."""
    rondas = (registro or {}).get("rounds") or []
    if not rondas:
        return "Ronda 1 (ciega): auditoría completa del contrato."
    abiertos = [h["id"] for h in _todos(registro or {}) if h["disposition"] == "ABIERTO"]
    if abiertos:
        return (
            f"Hay {len(abiertos)} hallazgo(s) abierto(s) ({', '.join(abiertos)}): decidí cada uno "
            "(CORREGIDO, ACEPTADO o FALSO_POSITIVO) antes de otra ronda."
        )
    ultima = rondas[-1]
    if ultima.get("kind") == "cierre":
        if ultima["verdict"] == "CERRADA":
            return "La ronda de cierre dio CERRADA: la auditoría terminó, se puede firmar."
        return (
            "La ronda de cierre dio CON_RESERVAS y están todas decididas: la auditoría terminó. "
            "Firmá, o abrí un Change Request si hay que cambiar el contrato. No abras otra ronda."
        )
    validos = [
        h
        for h in ultima.get("findings") or []
        if h["severity"] in BLOQUEANTES and h["disposition"] != "FALSO_POSITIVO"
    ]
    if not validos and len(rondas) == 1:
        return (
            "La ronda 1 no dejó CRITICAL ni HIGH válidos: no hace falta otra ronda, "
            "se puede firmar."
        )
    if not validos:
        return (
            f"La ronda {len(rondas)} no dejó CRITICAL ni HIGH válidos. Antes de firmar podés hacer "
            "una ronda de cierre (veredicto final sobre el contrato acumulado); es opcional y se "
            "puede firmar sin ella."
        )
    if len(rondas) >= MAX_RONDAS:
        return (
            f"Se llegó al tope de {MAX_RONDAS} rondas: no sigas auditando. Firmá, o abrí un Change "
            "Request si el problema es del contrato. Una ronda de cierre solo si la pedís "
            "expresamente."
        )
    return (
        f"Ronda {len(rondas) + 1} (verificación): comprobar las correcciones de la ronda "
        f"{len(rondas)} y auditar solo lo que cambió."
    )


def resumen(registro: dict[str, Any] | None) -> str:
    """Una línea con las rondas y las decisiones, para los informes."""
    if not registro or not registro.get("rounds"):
        return "sin rondas registradas"
    conteo = {d: 0 for d in DISPOSICIONES}
    for h in _todos(registro):
        conteo[h["disposition"]] += 1
    detalle = ", ".join(f"{n} {d.lower().replace('_', ' ')}" for d, n in conteo.items() if n)
    cierre = next((r for r in registro["rounds"] if r.get("kind") == "cierre"), None)
    final = f"; cierre {cierre['verdict']}" if cierre else ""
    return f"{len(registro['rounds'])} ronda(s); hallazgos: {detalle or 'ninguno'}{final}"


def _por_id(texto: str) -> dict[str, str]:
    return {c.id: sin_formato(c.linea) for c in Contrato(requirements=texto).clausulas()}


def _props(texto: str) -> dict[str, str]:
    return {p.id: p.fila.strip() for p in Contrato(design=texto).propiedades()}


def cambios_desde(spec: Path, commit: str) -> dict[str, list[str]] | None:
    """Cláusulas y propiedades nuevas, modificadas y quitadas desde `commit`; `None` sin base."""
    antes_req = contenido_en_commit(commit, spec / "requirements.md")
    antes_dis = contenido_en_commit(commit, spec / "design.md")
    if antes_req is None or antes_dis is None:
        return None
    req_antes, req_ahora = (
        _por_id(antes_req.decode("utf-8", "replace")),
        _por_id((spec / "requirements.md").read_text(encoding="utf-8")),
    )
    pro_antes, pro_ahora = (
        _props(antes_dis.decode("utf-8", "replace")),
        _props((spec / "design.md").read_text(encoding="utf-8")),
    )
    resultado = {
        "clausulas_nuevas": sorted(set(req_ahora) - set(req_antes)),
        "clausulas_modificadas": sorted(
            i for i in set(req_ahora) & set(req_antes) if req_ahora[i] != req_antes[i]
        ),
        "clausulas_quitadas": sorted(set(req_antes) - set(req_ahora)),
        "propiedades_nuevas": sorted(set(pro_ahora) - set(pro_antes)),
        "propiedades_modificadas": sorted(
            i for i in set(pro_ahora) & set(pro_antes) if pro_ahora[i] != pro_antes[i]
        ),
        "propiedades_quitadas": sorted(set(pro_antes) - set(pro_ahora)),
    }
    cambiadas = set(resultado["clausulas_nuevas"]) | set(resultado["clausulas_modificadas"])
    citan = [
        p.id
        for p in Contrato(design=(spec / "design.md").read_text(encoding="utf-8")).propiedades()
        if cambiadas & set(p.requisitos)
    ]
    resultado["propiedades_que_citan_cambiadas"] = sorted(
        set(citan)
        - set(resultado["propiedades_nuevas"])
        - set(resultado["propiedades_modificadas"])
    )
    return resultado


def _lista(ids: list[str]) -> str:
    return ", ".join(f"`{i}`" for i in ids) if ids else "ninguna"


def _rondas_hechas(registro: dict[str, Any]) -> list[str]:
    lineas = []
    for r in registro["rounds"]:
        hs = r.get("findings") or []
        por = {d: sum(h["disposition"] == d for h in hs) for d in DISPOSICIONES}
        lineas.append(
            f"- Ronda {r['round']} ({r['kind']}, contrato en `{r['contract_commit']}`): {len(hs)} "
            f"hallazgo(s), {por['CORREGIDO']} corregido(s), {por['ACEPTADO']} aceptado(s), "
            f"{por['FALSO_POSITIVO']} falso(s) positivo(s)"
        )
    return lineas


def previas(spec: Path, feature: str, registro: dict[str, Any], *, cierre: bool = False) -> str:
    """Contenido de `rondas-previas.md`: lo decidido y lo que cambió, para la ronda que sigue.

    En la ronda de cierre el diff es acumulado: desde el contrato de la ronda 1.
    """
    rondas = registro["rounds"]
    ultima = rondas[-1]
    base = rondas[0] if cierre else ultima
    if cierre:
        encabezado = [
            f"# Rondas previas — {feature}",
            f"Ronda a auditar: **{len(rondas) + 1} (cierre)**: el veredicto final.",
            "",
            "No es una auditoría completa. Con el historial y el diff acumulado desde la ronda 1, "
            "comprobá que las correcciones siguen vigentes y que los cambios de rondas distintas "
            "no chocan entre sí.",
            "",
            "## Rondas hechas",
            *_rondas_hechas(registro),
        ]
    else:
        encabezado = [
            f"# Rondas previas — {feature}",
            f"Ronda a auditar: **{len(rondas) + 1} (verificación)**. "
            f"Última ronda: {len(rondas)}, sobre "
            f"el contrato del commit `{ultima['contract_commit']}`.",
            "",
            "No es una auditoría completa: lo que no cambió ya se auditó y se decidió.",
        ]
    lineas = [*encabezado, "", "## Corregidos: verificá que la corrección quedó bien"]
    corregidos = [h for h in _todos(registro) if h["disposition"] == "CORREGIDO"]
    aceptados = [h for h in _todos(registro) if h["disposition"] in {"ACEPTADO", "FALSO_POSITIVO"}]
    lineas += [
        f"- `{h['id']}` [{h['severity']}] `{h['clause']}`: {h['summary']} "
        f"→ corrección: {h['reason']}"
        for h in corregidos
    ] or ["- ninguno"]
    lineas += ["", "## Aceptados y falsos positivos: no los reabras sin evidencia nueva"]
    lineas += [
        f"- `{h['id']}` [{h['severity']}] `{h['clause']}`: {h['summary']} → {h['disposition']} por "
        f"{h['decided_by']}: {h['reason']}"
        for h in aceptados
    ] or ["- ninguno"]
    cambios = cambios_desde(spec, base["contract_commit"])
    lineas += [
        "",
        "## Qué cambió en el contrato desde la ronda 1 (acumulado)"
        if cierre
        else "## Qué cambió en el contrato desde la ronda anterior",
    ]
    if cambios is None:
        lineas.append(
            "- No se pudo leer el contrato del commit anterior: no hay base para comparar. Auditá "
            "el contrato completo con el criterio de severidad."
        )
    else:
        lineas += [
            f"- Cláusulas nuevas: {_lista(cambios['clausulas_nuevas'])}",
            f"- Cláusulas modificadas: {_lista(cambios['clausulas_modificadas'])}",
            f"- Cláusulas quitadas: {_lista(cambios['clausulas_quitadas'])}",
            f"- Propiedades nuevas: {_lista(cambios['propiedades_nuevas'])}",
            f"- Propiedades modificadas: {_lista(cambios['propiedades_modificadas'])}",
            f"- Propiedades quitadas: {_lista(cambios['propiedades_quitadas'])}",
            "- Propiedades que citan una cláusula cambiada: "
            f"{_lista(cambios['propiedades_que_citan_cambiadas'])}",
            "",
            "Alcance de la ronda: esas cláusulas y propiedades, más las que las citan o las citan "
            "a ellas. Nada más.",
        ]
    return "\n".join(lineas) + "\n"


def _spec_de(feature: str) -> Path:
    spec = find_spec(feature)
    if spec is None:
        raise RondasError(f"no existe la spec de {feature}")
    return spec


def _registro_valido(spec: Path, feature: str) -> dict[str, Any] | None:
    registro = cargar(spec)
    if registro is None:
        return None
    fallas = errores(registro, feature)
    if fallas:
        raise RondasError(f"{ARCHIVO} inválido:\n- " + "\n- ".join(fallas))
    return registro


def lineas_para_el_registro(spec: Path, feature: str) -> list[str]:
    """Lo que `registrar_auditoria_spec` muestra al terminar: el estado de las rondas."""
    try:
        registro = _registro_valido(spec, feature)
    except RondasError as exc:
        return [f"Aviso: {exc}"]
    if registro is None:
        return [
            f"Para llevar las rondas, creá {ARCHIVO} desde `.kiro/spec-templates/` y registrá los "
            "hallazgos y qué se decidió con cada uno."
        ]
    return [f"Rondas: {resumen(registro)}.", f"Recomendación: {recomendacion(registro)}"]


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    sub = parser.add_subparsers(dest="orden", required=True)
    for nombre in ("estado", "validar", "preparar"):
        p = sub.add_parser(nombre)
        p.add_argument("--feature", required=True)
        if nombre == "preparar":
            p.add_argument("--destino", type=Path, required=True, help="carpeta del clean-room")
            p.add_argument(
                "--cierre", action="store_true", help="ronda de cierre: historial y diff acumulado"
            )
    args = parser.parse_args()
    try:
        spec = _spec_de(args.feature)
        registro = _registro_valido(spec, args.feature)
        if args.orden == "validar":
            print(f"[rondas] {args.feature}: {ARCHIVO if registro else 'sin registro'} ok.")
            return 0
        if args.orden == "estado":
            print(f"[rondas] {args.feature}: {resumen(registro)}.")
            print(f"Recomendación: {recomendacion(registro)}")
            return 0
        if registro is None or not registro["rounds"]:
            raise RondasError("no hay rondas previas: la ronda 1 es ciega y no lleva este archivo")
        abiertos = [h["id"] for h in _todos(registro) if h["disposition"] == "ABIERTO"]
        if abiertos:
            raise RondasError(f"hay hallazgos abiertos ({', '.join(abiertos)}): decidilos primero")
        if registro["rounds"][-1].get("kind") == "cierre":
            raise RondasError("la auditoría ya terminó con la ronda de cierre: no hay otra ronda")
        if args.cierre and len(registro["rounds"]) < 2:
            raise RondasError("el cierre viene después de al menos una ronda de verificación")
        if not args.destino.is_dir():
            raise RondasError(f"{args.destino} no es una carpeta")
        salida = args.destino / PREVIAS
        if salida.exists():
            raise RondasError(f"{salida} ya existe: no se pisa")
        salida.write_text(
            previas(spec, args.feature, registro, cierre=args.cierre), encoding="utf-8"
        )
    except RondasError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"[rondas] {args.feature}: {PREVIAS} listo en {args.destino}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
