"""Controles verificables para auditorías spec-only de Features XS.

El auditor puede recomendar cambios, pero no reabrir una decisión aprobada. En una
Feature XS solamente una contradicción directa, documentada contra una decisión del
manifiesto, puede dejar un bloqueante abierto. Las deudas de plataforma quedan en la
evidencia y nunca cuentan como bloqueantes.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

NOMBRE_ARCHIVO = "auditoria-xs-alcance.yaml"
_DECLARACION = "## Declaración de alcance XS"
_HALLAZGOS = "## Hallazgos"
_DEUDAS = "## Deudas de plataforma"
_RESULTADO = "## Resultado"
_SIN_HALLAZGOS = "Sin hallazgos."
_SIN_DEUDAS = "Sin deudas de plataforma."
_SHA = re.compile(r"^\s*- \*\*Scope SHA-256\*\*:\s*`([0-9a-f]{64})`\s*$", re.MULTILINE)
_HALLAZGO = re.compile(
    r"^- \*\*severidad:\*\*\s*`(CRITICAL|HIGH|MEDIUM|LOW)`\s*\n"
    r"  \*\*ámbito:\*\*\s*`(FUNCIONAL|CONTRADICCION_DIRECTA|PLATAFORMA)`\s*\n"
    r"  \*\*cláusulas afectadas:\*\*\s*([^\n]+)\n"
    r"  \*\*decisión aprobada:\*\*\s*([^\n]+)\n"
    r"  \*\*pasajes incompatibles:\*\*\s*([^\n]+)\n"
    r"  \*\*qué dice el contrato:\*\*\s*(\S[^\n]*)\n"
    r"  \*\*recomendación para Spec Architect:\*\*\s*(\S[^\n]*)\s*$",
    re.MULTILINE,
)
_DEUDA = re.compile(
    r"^- \*\*id:\*\*\s*`([A-Z][A-Z0-9-]+)`\s*\n"
    r"  \*\*tema:\*\*\s*(\S[^\n]*)\n"
    r"  \*\*riesgo:\*\*\s*(\S[^\n]*)\n"
    r"  \*\*origen:\*\*\s*(\S[^\n]*)\n"
    r"  \*\*siguiente destino:\*\*\s*(\S[^\n]*)\s*$",
    re.MULTILINE,
)
_TOTALES = re.compile(
    r"^\*\*Total: CRITICAL (\d+), HIGH (\d+), MEDIUM (\d+), LOW (\d+)\.\*\*$",
    re.MULTILINE,
)
_BLOQUEANTES = re.compile(r"^- \*\*Bloqueantes abiertos:\*\* `(\d+)`$", re.MULTILINE)
_REQ = re.compile(r"\bREQ-\d{2}\.\d+\b")
_NINGUNA = "`—`"


class AlcanceXSError(ValueError):
    """El alcance XS o el informe no permite registrar la auditoría."""


@dataclass(frozen=True)
class AlcanceXS:
    ruta: Path
    clausulas: set[str]
    decisiones: dict[str, set[str]]


@dataclass(frozen=True)
class HallazgoXS:
    severidad: str
    ambito: str
    clausulas: set[str]
    decision: str
    pasajes: tuple[tuple[str, str], ...]


def sha256_de_archivo(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def alcance_xs(spec: Path) -> AlcanceXS | None:
    """Devuelve el manifiesto de una Feature XS y valida sus referencias."""
    meta = yaml.safe_load((spec / "feature-meta.yaml").read_text(encoding="utf-8"))
    if not isinstance(meta, dict) or (meta.get("sizing") or {}).get("t_shirt") != "XS":
        return None
    ruta = spec / NOMBRE_ARCHIVO
    if not ruta.is_file():
        raise AlcanceXSError(f"falta {NOMBRE_ARCHIVO}: una Feature XS debe congelar su alcance")
    datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    clausulas = datos.get("clausulas_funcionales") if isinstance(datos, dict) else None
    decisiones = datos.get("decisiones_aprobadas") if isinstance(datos, dict) else None
    if (
        not isinstance(clausulas, list)
        or not clausulas
        or not all(isinstance(item, str) and _REQ.fullmatch(item) for item in clausulas)
    ):
        raise AlcanceXSError(f"{NOMBRE_ARCHIVO} debe declarar clausulas_funcionales REQ-XX.N")
    if not isinstance(decisiones, list) or not decisiones:
        raise AlcanceXSError(f"{NOMBRE_ARCHIVO} debe declarar decisiones_aprobadas")
    decisiones_por_id: dict[str, set[str]] = {}
    for decision in decisiones:
        if not isinstance(decision, dict) or not isinstance(decision.get("id"), str):
            raise AlcanceXSError(f"{NOMBRE_ARCHIVO} tiene una decisión aprobada inválida")
        referencias = decision.get("clausulas")
        if (
            not isinstance(referencias, list)
            or not referencias
            or not all(isinstance(item, str) and item in clausulas for item in referencias)
        ):
            raise AlcanceXSError(
                f"la decisión {decision['id']!r} debe citar clausulas_funcionales congeladas"
            )
        decisiones_por_id[decision["id"]] = set(referencias)
    if len(decisiones_por_id) != len(decisiones):
        raise AlcanceXSError(f"{NOMBRE_ARCHIVO} repite una decisión aprobada")
    return AlcanceXS(ruta=ruta, clausulas=set(clausulas), decisiones=decisiones_por_id)


def _seccion(texto: str, inicio: str, fin: str | None) -> str:
    try:
        desde = texto.index(inicio) + len(inicio)
        hasta = len(texto) if fin is None else texto.index(fin, desde)
    except ValueError as exc:
        requerido = inicio if fin is None else f"{inicio}, {fin}"
        raise AlcanceXSError(f"el informe XS debe incluir {requerido}") from exc
    return texto[desde:hasta].strip()


def _referencias(texto: str) -> set[str]:
    return set(_REQ.findall(texto))


def _pasajes_incompatibles(texto: str) -> tuple[tuple[str, str], ...]:
    if texto.strip() == _NINGUNA:
        return ()
    coincidencia = re.fullmatch(
        r"`(REQ-\d{2}\.\d+)`\s*=\s*`([^`\n]+)`\s*↔\s*"
        r"`(REQ-\d{2}\.\d+)`\s*=\s*`([^`\n]+)`",
        texto.strip(),
    )
    if coincidencia is None:
        raise AlcanceXSError("los pasajes incompatibles XS deben citar dos REQ y su texto aprobado")
    primero, texto_primero, segundo, texto_segundo = coincidencia.groups()
    if primero == segundo:
        raise AlcanceXSError("los pasajes incompatibles XS deben citar dos cláusulas distintas")
    return ((primero, texto_primero), (segundo, texto_segundo))


def _pasaje_aprobado(alcance: AlcanceXS, clausula: str) -> str:
    requisitos = alcance.ruta.parent / "requirements.md"
    if not requisitos.is_file():
        raise AlcanceXSError("faltan requirements.md para verificar los pasajes XS")
    patron = re.compile(rf"^- \*\*`{re.escape(clausula)}`[^`]*\*\*:\s*`([^`\n]+)`$", re.MULTILINE)
    coincidencias = [str(item) for item in patron.findall(requisitos.read_text(encoding="utf-8"))]
    if len(coincidencias) != 1:
        raise AlcanceXSError(f"no se puede verificar el pasaje aprobado de {clausula}")
    return coincidencias[0]


def _validar_pasajes_contradiccion(alcance: AlcanceXS, hallazgo: HallazgoXS) -> None:
    decision_clausulas = alcance.decisiones.get(hallazgo.decision.strip("`"))
    if decision_clausulas is None or len(hallazgo.pasajes) != 2:
        raise AlcanceXSError(
            "una contradicción directa XS debe citar dos pasajes aprobados incompatibles"
        )
    citadas = {clausula for clausula, _ in hallazgo.pasajes}
    if not citadas <= hallazgo.clausulas or not citadas <= decision_clausulas:
        raise AlcanceXSError(
            "los pasajes de una contradicción XS deben pertenecer a la decisión aprobada citada"
        )
    for clausula, pasaje in hallazgo.pasajes:
        if pasaje != _pasaje_aprobado(alcance, clausula):
            raise AlcanceXSError(
                f"el pasaje citado para {clausula} no coincide con requirements.md aprobado"
            )


def _validar_hallazgos(alcance: AlcanceXS, seccion: str) -> tuple[list[HallazgoXS], int]:
    if seccion == _SIN_HALLAZGOS:
        return [], 0
    hallazgos = [
        HallazgoXS(
            severidad=severidad,
            ambito=ambito,
            clausulas=_referencias(clausulas),
            decision=decision.strip(),
            pasajes=_pasajes_incompatibles(pasajes),
        )
        for severidad, ambito, clausulas, decision, pasajes, _, _ in _HALLAZGO.findall(seccion)
    ]
    if not hallazgos or seccion.count("**severidad:**") != len(hallazgos):
        raise AlcanceXSError("los hallazgos XS no usan el formato verificable requerido")
    bloqueantes = 0
    for hallazgo in hallazgos:
        if hallazgo.ambito == "CONTRADICCION_DIRECTA":
            if (
                hallazgo.severidad not in {"CRITICAL", "HIGH"}
                or hallazgo.decision.strip("`") not in alcance.decisiones
                or not hallazgo.clausulas
                or not hallazgo.clausulas <= alcance.clausulas
            ):
                raise AlcanceXSError(
                    "una contradicción directa XS debe ser CRITICAL/HIGH, citar una decisión "
                    "aprobada y solo cláusulas funcionales congeladas"
                )
            _validar_pasajes_contradiccion(alcance, hallazgo)
            bloqueantes += 1
            continue
        if hallazgo.pasajes:
            raise AlcanceXSError(
                "solo una contradicción directa XS puede citar pasajes incompatibles"
            )
        if hallazgo.severidad in {"CRITICAL", "HIGH"}:
            raise AlcanceXSError(
                "solo una CONTRADICCION_DIRECTA contra una decisión aprobada puede contar como "
                "bloqueante"
            )
        if hallazgo.ambito == "FUNCIONAL":
            if not hallazgo.clausulas or not hallazgo.clausulas <= alcance.clausulas:
                raise AlcanceXSError(
                    "una recomendación funcional XS debe citar solo cláusulas funcionales "
                    "congeladas"
                )
            if hallazgo.decision != _NINGUNA:
                raise AlcanceXSError("una recomendación FUNCIONAL no reabre una decisión aprobada")
        elif hallazgo.ambito == "PLATAFORMA":
            if hallazgo.clausulas or hallazgo.decision != _NINGUNA:
                raise AlcanceXSError("una deuda PLATAFORMA no cita ni reabre el contrato congelado")
    return hallazgos, bloqueantes


def _validar_deudas(seccion: str, hallazgos: list[HallazgoXS]) -> None:
    deudas_plataforma = sum(h.ambito == "PLATAFORMA" for h in hallazgos)
    if not deudas_plataforma:
        if seccion != _SIN_DEUDAS:
            raise AlcanceXSError("sin hallazgos PLATAFORMA, la sección de deudas debe indicarlo")
        return
    deudas = _DEUDA.findall(seccion)
    if len(deudas) < deudas_plataforma or seccion.count("**id:**") != len(deudas):
        raise AlcanceXSError("cada deuda PLATAFORMA XS debe quedar registrada con destino")
    ids = [deuda[0] for deuda in deudas]
    if len(ids) != len(set(ids)):
        raise AlcanceXSError("la sección de deudas XS repite un id")


def _validar_resultado(seccion: str, hallazgos: list[HallazgoXS], bloqueantes: int) -> None:
    coincidencias = _TOTALES.findall(seccion)
    abiertos = _BLOQUEANTES.findall(seccion)
    if len(coincidencias) != 1 or len(abiertos) != 1:
        raise AlcanceXSError("el resultado XS debe declarar un total y los bloqueantes abiertos")
    totales = tuple(int(valor) for valor in coincidencias[0])
    calculados = tuple(
        sum(h.severidad == severidad for h in hallazgos)
        for severidad in ("CRITICAL", "HIGH", "MEDIUM", "LOW")
    )
    if totales != calculados:
        raise AlcanceXSError("los totales XS no coinciden con los hallazgos estructurados")
    if int(abiertos[0]) != bloqueantes:
        raise AlcanceXSError("los bloqueantes XS deben contar solo contradicciones directas")


def verificar_informe_kiro(spec: Path, informe: bytes, bloqueantes: int) -> None:
    """Valida el formato XS y evita que una recomendación se convierta en bloqueo."""
    alcance = alcance_xs(spec)
    if alcance is None:
        return
    texto = informe.decode("utf-8", errors="replace")
    if texto.count(_DECLARACION) != 1:
        raise AlcanceXSError("el informe XS debe declarar exactamente un alcance auditado")
    declarada = _SHA.search(texto)
    if declarada is None or declarada.group(1) != sha256_de_archivo(alcance.ruta):
        raise AlcanceXSError("el informe XS no está atado al manifiesto de alcance vigente")
    hallazgos = _validar_hallazgos(alcance, _seccion(texto, _HALLAZGOS, _DEUDAS))
    _validar_deudas(_seccion(texto, _DEUDAS, _RESULTADO), hallazgos[0])
    _validar_resultado(_seccion(texto, _RESULTADO, None), hallazgos[0], hallazgos[1])
    if bloqueantes != hallazgos[1]:
        raise AlcanceXSError("--bloqueantes-abiertos debe contar solo contradicciones directas XS")


def verificar_reporte_gatekeeper(spec: Path, hallazgos: object) -> int | None:
    """Devuelve los bloqueantes XS; en otras tallas conserva el contrato previo."""
    alcance = alcance_xs(spec)
    if alcance is None:
        return None
    if not isinstance(hallazgos, list):
        raise AlcanceXSError("el reporte XS no contiene una lista de hallazgos")
    bloqueantes = 0
    for hallazgo in hallazgos:
        if not isinstance(hallazgo, dict):
            raise AlcanceXSError("el reporte XS contiene un hallazgo inválido")
        severidad = hallazgo.get("severity")
        ambito = hallazgo.get("scope")
        clausulas = hallazgo.get("requirements")
        decision = hallazgo.get("approved_decision")
        pasajes = hallazgo.get("contradictory_passages")
        if severidad not in {"CRITICAL", "HIGH", "MEDIUM", "LOW"}:
            raise AlcanceXSError("cada hallazgo XS del Gatekeeper necesita una severidad válida")
        if ambito not in {"FUNCIONAL", "CONTRADICCION_DIRECTA", "PLATAFORMA"}:
            raise AlcanceXSError("cada hallazgo XS del Gatekeeper necesita scope verificable")
        if ambito == "CONTRADICCION_DIRECTA":
            if (
                severidad not in {"CRITICAL", "HIGH"}
                or decision not in alcance.decisiones
                or not isinstance(clausulas, list)
                or not clausulas
                or not set(clausulas) <= alcance.clausulas
            ):
                raise AlcanceXSError(
                    "una contradicción directa XS del Gatekeeper debe citar decisión y "
                    "cláusulas congeladas"
                )
            if not isinstance(pasajes, list) or len(pasajes) != 2:
                raise AlcanceXSError(
                    "una contradicción directa XS del Gatekeeper debe citar dos pasajes aprobados"
                )
            try:
                evidencia = tuple(
                    (item["requirement"], item["passage"])
                    for item in pasajes
                    if isinstance(item, dict)
                    and isinstance(item.get("requirement"), str)
                    and isinstance(item.get("passage"), str)
                )
            except (KeyError, TypeError) as exc:
                raise AlcanceXSError(
                    "los pasajes XS del Gatekeeper deben tener requirement y passage de texto"
                ) from exc
            if len(evidencia) != 2:
                raise AlcanceXSError(
                    "los pasajes XS del Gatekeeper deben tener requirement y passage de texto"
                )
            _validar_pasajes_contradiccion(
                alcance,
                HallazgoXS(
                    severidad=severidad,
                    ambito=ambito,
                    clausulas=set(clausulas),
                    decision=decision,
                    pasajes=evidencia,
                ),
            )
            bloqueantes += 1
            continue
        if pasajes not in (None, []):
            raise AlcanceXSError(
                "solo una contradicción directa XS puede citar pasajes incompatibles"
            )
        if severidad in {"CRITICAL", "HIGH"}:
            raise AlcanceXSError(
                "solo una CONTRADICCION_DIRECTA puede contar como bloqueante en un reporte XS"
            )
        if ambito == "FUNCIONAL":
            if (
                not isinstance(clausulas, list)
                or not clausulas
                or not set(clausulas) <= alcance.clausulas
                or decision is not None
            ):
                raise AlcanceXSError("una recomendación FUNCIONAL XS no puede reabrir una decisión")
        elif clausulas not in (None, []) or decision is not None:
            raise AlcanceXSError("una deuda PLATAFORMA XS no puede citar el contrato congelado")
    return bloqueantes


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.parse_args()
