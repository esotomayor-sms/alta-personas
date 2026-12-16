"""Registra la auditoría spec-only del Gate 1, atada al contrato que se auditó.

Uso, según quién la ejecutó:

    # Una sesión de Kiro (sesión nueva, modelo de otra familia, solo el contrato y el steering).
    # El informe es lo que respondió el modelo, guardado tal cual en un archivo.
    python -m scripts.sfgf.registrar_auditoria_spec --feature FEAT-002 --ejecutor kiro \\
        --modelo <ID de /model> --informe informe.md --bloqueantes-abiertos 0 \\
        --resumen "Sin hallazgos CRITICAL ni HIGH."

    # El Gatekeeper en modo spec-only, con el motor oficial (Gemini)
    python -m scripts.sfgf.registrar_auditoria_spec --feature FEAT-002 --ejecutor gatekeeper \\
        --reporte validation-report.json

Escribe `auditoria-spec.md` en la carpeta de la spec con el hash de `requirements.md` y de
`design.md`, el ejecutor, el modelo y su familia, los hallazgos bloqueantes abiertos y quién lo
registró, y copia la evidencia a `auditoria-spec-evidencia.md|json`. La auditoría es opcional:
`sign_gate1` no la exige. Un cambio posterior del contrato deja el registro desactualizado.

Reglas (falla cerrada):
- La familia del auditor tiene que ser distinta de la del constructor. Sale del `modelId` de los
  pasos `wf-coder` del workflow, o de `--familia-constructor` si el contrato lo redactó otro modelo.
- Del Gatekeeper solo se acepta el reporte del motor oficial, del modo `spec-only`, de esta Feature
  y de este contrato. Los reportes de un gateway alternativo (por ejemplo GLM) y los de respuestas
  grabadas (`fixtures`) no se aceptan hasta que ese validador esté calibrado.
- Para una Feature XS, el conteo bloqueante solo puede provenir de una contradicción directa contra
  una decisión aprobada. Recomendaciones funcionales y deudas de plataforma se registran, pero no
  bloquean ni reabren el contrato.
- Un reporte REJECTED se registra, pero deja bloqueantes abiertos: la auditoría no queda en verde.

La garantía es distinta: el Gatekeeper arma un clean-room y valida el formato; con Kiro el
aislamiento lo declara quien registra, y el archivo lo deja escrito.

Salida: 0 = registrado, 1 = no se puede registrar, 2 = error de uso.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from .auditoria_spec import ARCHIVO, EJECUTORES, EVIDENCIA, contenido_en_commit, sha256_de
from .check_workflow import (
    _MARCADOR,
    WORKFLOW_POR_DEFECTO,
    _aplanar,
    _cargar_familias,
    familia_de,
)
from .gate2_registro import ESQUEMAS_ADMITIDOS, VEREDICTOS, existe_commit
from .helpers import find_spec, repo_root
from .identidad import resolver
from .rondas_auditoria_spec import lineas_para_el_registro
from .xs_audit_scope import (
    AlcanceXSError,
    verificar_informe_kiro,
    verificar_reporte_gatekeeper,
)

_MAX_RESUMEN = 2000
_MAX_EVIDENCIA = 2_000_000  # bytes: el informe de una sesión o el reporte del Gatekeeper
_VERSION = re.compile(r"\*\*Versi[oó]n\*\*:\s*`(\d+\.\d+\.\d+)`")
_SEVERIDADES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
_BLOQUEANTES = ("CRITICAL", "HIGH")
_MOTOR_OFICIAL = "google-antigravity-sdk"
_FAMILIA_MOTOR_OFICIAL = "google"
_CAMPOS_DEL_REPORTE = (
    "schema_version",
    "feature_id",
    "spec_version",
    "evaluated_commit",
    "mode",
    "verdict",
    "validator_engine",
    "gatekeeper_version",
)
_GARANTIA = {
    "kiro": (
        "sesión de Kiro: el aislamiento (sesión nueva, solo el contrato y el steering) lo declara "
        "quien registra; el tooling no lo puede comprobar"
    ),
    "gatekeeper": "clean-room, formato y referencias verificados por el Gatekeeper",
}


class AuditoriaError(Exception):
    """La auditoría no se puede registrar."""


def familias_del_constructor(
    workflow: Path, familias: dict[str, str], declarada: str | None
) -> set[str]:
    """Familias del constructor: la declarada o la de los pasos `wf-coder` del workflow."""
    if declarada:
        return {declarada.strip().lower()}
    if not workflow.is_file():
        raise AuditoriaError(
            f"no existe el workflow {workflow}: no se sabe de qué familia es el constructor; "
            "declarala con --familia-constructor"
        )
    try:
        datos = yaml.safe_load(workflow.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise AuditoriaError(f"no se pudo leer {workflow}: {exc}") from exc
    if not isinstance(datos, dict):
        raise AuditoriaError(f"{workflow} no es un workflow válido")
    encontradas: set[str] = set()
    for paso in _aplanar(datos.get("steps") or []):
        if paso.get("agent") != "wf-coder":
            continue
        id_, modelo = str(paso.get("id", "?")), paso.get("modelId")
        if not modelo or _MARCADOR.match(str(modelo)):
            raise AuditoriaError(
                f"el paso {id_} del workflow no tiene un modelId real: reemplazá los marcadores "
                "(`init_project --coder`) o declará la familia con --familia-constructor"
            )
        familia = familia_de(str(modelo), familias)
        if familia is None:
            raise AuditoriaError(
                f"no se conoce la familia de {modelo!r} (paso {id_}): agregala con --familias "
                "o declarala con --familia-constructor"
            )
        encontradas.add(familia)
    if not encontradas:
        raise AuditoriaError(
            f"{workflow} no tiene ningún paso wf-coder; declará la familia con "
            "--familia-constructor"
        )
    return encontradas


def exigir_familia_distinta(auditor: str, constructor: set[str]) -> None:
    if auditor in constructor:
        raise AuditoriaError(
            f"el auditor es de la familia {auditor!r}, la misma que el constructor "
            f"({', '.join(sorted(constructor))}): la segunda opinión tiene que ser de otra familia"
        )


def verificar_motor(motor: str) -> None:
    """Solo el motor oficial del Gatekeeper cuenta; el resto falla cerrado."""
    if motor == _MOTOR_OFICIAL:
        return
    if motor == "fixtures":
        raise AuditoriaError(
            "el reporte es del backend `fixtures` (respuestas grabadas): no es una auditoría "
            "real y no se acepta"
        )
    if motor.startswith(f"{_MOTOR_OFICIAL} (gateway alternativo"):
        raise AuditoriaError(
            f"el reporte es de un gateway alternativo ({motor}): no se acepta hasta que ese "
            "validador esté calibrado. Usá el motor oficial del Gatekeeper o una sesión de Kiro"
        )
    raise AuditoriaError(f"motor del reporte desconocido: {motor!r}")


def leer_reporte(contenido: bytes, feature_id: str) -> dict[str, Any]:
    """Valida un reporte del Gatekeeper spec-only: formato, Feature, modo, motor y veredicto."""
    try:
        datos = json.loads(contenido)
    except (ValueError, UnicodeDecodeError) as exc:
        raise AuditoriaError(f"el reporte no es un JSON válido ({type(exc).__name__})") from exc
    if not isinstance(datos, dict):
        raise AuditoriaError("el reporte no es un objeto JSON")
    for nombre in _CAMPOS_DEL_REPORTE:
        if not isinstance(datos.get(nombre), str) or not datos[nombre]:
            raise AuditoriaError(f"al reporte le falta el campo de texto `{nombre}`")
    if not isinstance(datos.get("findings"), list):
        raise AuditoriaError("al reporte le falta la lista `findings`")
    if datos["schema_version"] not in ESQUEMAS_ADMITIDOS:
        raise AuditoriaError(
            f"el esquema {datos['schema_version']} del reporte no es soportado por este tooling "
            f"(admite {', '.join(sorted(ESQUEMAS_ADMITIDOS))}): actualizá el tooling o el "
            "Gatekeeper"
        )
    if datos["mode"] != "spec-only":
        raise AuditoriaError(
            f"el reporte es del modo `{datos['mode']}`: solo el modo `spec-only` sirve para el "
            "Gate 1"
        )
    if datos["verdict"] not in VEREDICTOS:
        raise AuditoriaError(f"el veredicto `{datos['verdict']}` no es válido")
    if datos["feature_id"] != feature_id:
        raise AuditoriaError(
            f"el reporte es de {datos['feature_id']}, no de {feature_id}: no se registra"
        )
    for hallazgo in datos["findings"]:
        if not isinstance(hallazgo, dict) or hallazgo.get("severity") not in _SEVERIDADES:
            raise AuditoriaError("el reporte tiene un hallazgo sin una severidad válida")
    verificar_motor(datos["validator_engine"])
    return datos


def exigir_contrato_auditado(datos: dict[str, Any], spec: Path, version: str | None) -> None:
    """El reporte evaluó exactamente el contrato que hoy está en la carpeta de la spec."""
    if version is None or datos["spec_version"] != version:
        raise AuditoriaError(
            f"el reporte es de la versión {datos['spec_version']} del contrato y requirements.md "
            f"declara {version or 'ninguna'}: volvé a auditar"
        )
    commit = datos["evaluated_commit"]
    if not existe_commit(commit):
        raise AuditoriaError(
            f"el commit evaluado ({commit[:12]}) no existe en este repositorio: no se puede "
            "comprobar qué contrato auditó"
        )
    for nombre in ("requirements.md", "design.md"):
        evaluado = contenido_en_commit(commit, spec / nombre)
        if evaluado is None or sha256_de(evaluado) != sha256_de((spec / nombre).read_bytes()):
            raise AuditoriaError(
                f"el reporte evaluó otra versión de {nombre} (o el contrato tenía cambios sin "
                "commitear al auditar): commiteá el contrato y volvé a auditar"
            )


def _ahora() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _una_linea(texto: str) -> bool:
    return "\n" not in texto and "\r" not in texto and "`" not in texto


def _entero_no_negativo(texto: str) -> int:
    try:
        valor = int(texto)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"{texto!r} no es un entero") from exc
    if valor < 0:
        raise argparse.ArgumentTypeError("debe ser 0 o más")
    return valor


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    parser.add_argument("--ejecutor", required=True, choices=EJECUTORES)
    kiro = parser.add_argument_group("solo con --ejecutor kiro")
    kiro.add_argument("--modelo", help="ID del modelo que auditó (el de `/model`)")
    kiro.add_argument("--informe", type=Path, help="archivo con lo que respondió la sesión")
    kiro.add_argument("--bloqueantes-abiertos", type=_entero_no_negativo)
    kiro.add_argument("--resumen")
    gatekeeper = parser.add_argument_group("solo con --ejecutor gatekeeper")
    gatekeeper.add_argument("--reporte", type=Path, help="validation-report.json del spec-only")
    parser.add_argument("--workflow", type=Path, help="workflow de donde sale la familia")
    parser.add_argument("--familias", type=Path, help="YAML prefijo: familia que amplía la tabla")
    parser.add_argument("--familia-constructor", help="familia del modelo que redactó el contrato")
    return parser


def _leer_evidencia(ruta: Path | None, nombre: str) -> bytes:
    if ruta is None or not ruta.is_file():
        raise AuditoriaError(f"{nombre} no existe o no es un archivo")
    contenido = ruta.read_bytes()
    if not contenido.strip() or len(contenido) > _MAX_EVIDENCIA:
        raise AuditoriaError(f"{nombre} está vacío o supera los {_MAX_EVIDENCIA} bytes")
    return contenido


def main() -> int:
    parser = _parser()
    args = parser.parse_args()
    es_kiro = args.ejecutor == "kiro"
    if es_kiro:
        faltan = [
            bandera
            for bandera, valor in (
                ("--modelo", args.modelo),
                ("--informe", args.informe),
                ("--bloqueantes-abiertos", args.bloqueantes_abiertos),
                ("--resumen", args.resumen),
            )
            if valor is None
        ]
        if faltan or args.reporte is not None:
            parser.error(
                "con --ejecutor kiro hacen falta --modelo, --informe, --bloqueantes-abiertos y "
                "--resumen, y no se usa --reporte"
                + (f" (falta {', '.join(faltan)})" if faltan else "")
            )
        resumen = args.resumen.strip()
        if not resumen or len(resumen) > _MAX_RESUMEN or not _una_linea(args.modelo.strip()):
            parser.error(
                f"--resumen es obligatorio (hasta {_MAX_RESUMEN} caracteres) y --modelo es una "
                "sola línea sin acentos graves"
            )
    elif (
        args.reporte is None
        or any(valor is not None for valor in (args.modelo, args.informe, args.resumen))
        or args.bloqueantes_abiertos is not None
    ):
        parser.error("con --ejecutor gatekeeper solo se usa --reporte")

    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    requisitos, diseno = spec / "requirements.md", spec / "design.md"
    if not requisitos.is_file() or not diseno.is_file():
        print(f"error: {args.feature} necesita requirements.md y design.md", file=sys.stderr)
        return 2
    version_declarada = _VERSION.search(requisitos.read_text(encoding="utf-8", errors="replace"))
    version = version_declarada.group(1) if version_declarada else None

    try:
        familias = _cargar_familias(args.familias)
        workflow = args.workflow or (repo_root() / WORKFLOW_POR_DEFECTO)
        constructor = familias_del_constructor(workflow, familias, args.familia_constructor)
        if es_kiro:
            modelo = args.modelo.strip()
            familia = familia_de(modelo, familias)
            if familia is None:
                raise AuditoriaError(
                    f"no se conoce la familia de {modelo!r}: agregala con --familias "
                    "(prefijo: familia)"
                )
            exigir_familia_distinta(familia, constructor)
            evidencia = _leer_evidencia(args.informe, "--informe")
            verificar_informe_kiro(spec, evidencia, args.bloqueantes_abiertos)
            extension, abiertos, quien_audito = ".md", args.bloqueantes_abiertos, modelo
            detalle = [f"- **Modelo**: `{modelo}`"]
        else:
            evidencia = _leer_evidencia(args.reporte, "--reporte")
            datos = leer_reporte(evidencia, args.feature)
            bloqueantes_xs = verificar_reporte_gatekeeper(spec, datos["findings"])
            exigir_familia_distinta(_FAMILIA_MOTOR_OFICIAL, constructor)
            exigir_contrato_auditado(datos, spec, version)
            familia = _FAMILIA_MOTOR_OFICIAL
            conteo = Counter(h["severity"] for h in datos["findings"])
            abiertos = (
                bloqueantes_xs
                if bloqueantes_xs is not None
                else sum(h["severity"] in _BLOQUEANTES for h in datos["findings"])
            )
            resumen = (
                f"Reporte del Gatekeeper {datos['gatekeeper_version']}: veredicto "
                f"{datos['verdict']}; " + ", ".join(f"{s} {conteo[s]}" for s in _SEVERIDADES) + "."
            )
            extension, quien_audito = ".json", datos["validator_engine"]
            detalle = [
                f"- **Motor**: `{datos['validator_engine']}`",
                f"- **Gatekeeper**: `{datos['gatekeeper_version']}`",
                f"- **Commit evaluado**: `{datos['evaluated_commit']}`",
                f"- **Veredicto**: `{datos['verdict']}`",
            ]
    except (AuditoriaError, AlcanceXSError, OSError, ValueError, yaml.YAMLError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    nombre_evidencia = f"{EVIDENCIA}{extension}"
    for vieja in (".md", ".json"):
        if vieja != extension:
            (spec / f"{EVIDENCIA}{vieja}").unlink(missing_ok=True)
    (spec / nombre_evidencia).write_bytes(evidencia)
    identidad = resolver()
    quien = identidad.para_firma() if identidad else "desconocido"
    (spec / ARCHIVO).write_text(
        f"# Auditoría spec-only — {args.feature}\n"
        f"- **Versión auditada**: `{version or 'sin declarar'}`\n"
        f"- **requirements_sha256**: `{sha256_de(requisitos.read_bytes())}`\n"
        f"- **design_sha256**: `{sha256_de(diseno.read_bytes())}`\n"
        f"- **Ejecutor**: `{args.ejecutor}`\n" + "\n".join(detalle) + "\n"
        f"- **Familia del auditor**: `{familia}`\n"
        f"- **Familia del constructor**: `{', '.join(sorted(constructor))}`\n"
        f"- **Garantías**: {_GARANTIA[args.ejecutor]}\n"
        f"- **Hallazgos bloqueantes abiertos**: {abiertos}\n"
        f"- **Evidencia**: `{nombre_evidencia}` (sha256 `{sha256_de(evidencia)}`)\n"
        f"- **Registrado**: {_ahora()} por {quien}\n"
        f"\n## Resumen\n{resumen}\n",
        encoding="utf-8",
    )
    print(
        f"[auditoria] {args.feature}: auditoría spec-only de {quien_audito} registrada "
        f"({abiertos} hallazgo(s) bloqueante(s) abierto(s))."
    )
    if abiertos:
        print("Es opcional y no bloquea el Gate 1: quien firma decide qué corregir.")
    for linea in lineas_para_el_registro(spec, args.feature):
        print(linea)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
