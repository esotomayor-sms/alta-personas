"""Aceptación del Gate 3 cláusula por cláusula, operada por una persona en su terminal.

Muestra cada cláusula de `requirements.md` con lo que mostró la demo (la salida del guion) y lo que
dejó el Gate 2 (la trazabilidad del reporte aprobado), pregunta «¿Acepta? [s/n]» y, con las
respuestas de la persona, completa las secciones 2 a 4 del recibo UAT y lo deja de solo lectura.

    uv run python -m scripts.sfgf.aceptar_clausulas --feature FEAT-XXX \\
        --recibo <recibo-UAT-FEAT-XXX-NNN.md> --corrida <corrida-guion.txt>

Lo ejecuta la persona que acepta (o el Spec Architect que firma por delegación) en una terminal
interactiva: se niega a correr si la entrada o la salida no son una terminal. Un agente puede
explicar cada cláusula, pero no ejecuta este comando ni le pasa respuestas (steering
`gates-humanos`); por eso el recibo dice `Completado por: persona`.

Antes de preguntar nada comprueba, y falla cerrado:
- que la Feature esté en `CLIENT_SHOWCASE` y este clon sea lo evaluado (`preview.verificar_gate3`);
- que la «Versión mostrada» del recibo y la de la corrida sean las de este clon, y que la corrida
  haya terminado;
- que la sección 1 del recibo esté completa, salvo la fecha, el SHA-256 de la corrida y el
  ambiente, que se completan acá;
- que el recibo no esté ya completado ni sea de solo lectura.

No firma ni registra: después la persona firma (`ssh-keygen -Y sign -n sfgf-uat`) y registra con
`registrar_aceptacion`. Salida: 0 = recibo completo, 1 = no cumple una condición o se canceló,
2 = error de uso.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from scripts.sfgf.config import ARQUITECTO, ConfigError, firmantes_gate3, recibos_gate3
from scripts.sfgf.gate2_registro import RegistroError, validar_reporte_gate2_aprobado
from scripts.sfgf.helpers import find_spec, load_yaml
from scripts.sfgf.preview import PreviewError, verificar_gate3

# Las mismas expresiones que usa `registrar_aceptacion` para leer el contrato y el recibo.
_CLAUSULA = re.compile(r"^- \*\*`(REQ-[A-Z0-9.-]+)` \(([^)]*)\)\*\*: (.*)$", re.M)
_MARCADOR = re.compile(r"<[^<>\n]{1,200}>")
_COMMIT_EVALUADO = re.compile(r"^Commit evaluado:\s*`?([0-9a-f]{40})`?\s*$", re.M)
_HEAD_MOSTRADO = re.compile(r"^HEAD mostrado:\s*`?([0-9a-f]{40})`?\s*$", re.M)
_PERFIL = re.compile(r"^Perfil:\s*(ligero|completo|remoto)\s*$", re.M)
_AMBIENTE = re.compile(r"^Ambiente:\s*(.*?)\s*$", re.M)
_COMPLETADO = re.compile(r"^Completado por:.*$", re.M)
_RESULTADO = re.compile(r"^Resultado:.*$", re.M)
_REFERENCIA = re.compile(r"^# Recibo UAT\b.*?`(?:FEAT|BUG)-[^`]+`.*?`([^`]+)`", re.M)
_SECCION = re.compile(r"^## (\d+)\.", re.M)

# Lo que imprime el guion de la plantilla (`scripts/showcase/guion.template.py`).
_PASO = re.compile(r"^\s*▶ Paso (\d+) — (.+?)\s*$")
_CUMPLE = re.compile(r"^\s*✔ Cumple: (.+?)\s*$")
_NO_CUMPLE = re.compile(r"^\s*✘ NO CUMPLE \(([^)]*)\)")
_VERSION_CORRIDA = re.compile(r"Commit evaluado: ([0-9a-f]{40}) · HEAD mostrado: ([0-9a-f]{40})")
_FIN_CORRIDA = re.compile(r"pasos (?:NO )?dieron el resultado esperado|El guion no tiene pasos")

AMBIENTES = ("preview local presencial", "preview local con pantalla compartida")
_MAX_TEXTO = 300
_TESTS_A_MOSTRAR = 4


class Cancelado(Exception):
    """La persona no confirmó: el recibo queda como estaba."""


class NoCumple(Exception):
    """Una condición previa no se cumple: no se pregunta nada."""


@dataclass(frozen=True)
class Clausula:
    req: str
    patron: str
    texto: str


@dataclass(frozen=True)
class PasoDemo:
    numero: int
    titulo: str
    cumple: bool


@dataclass(frozen=True)
class Respuesta:
    acepta: bool
    observacion: str


Preguntar = Callable[[str], str]
Escribir = Callable[[str], None]


# --- lectura ------------------------------------------------------------------------------------


def clausulas(requirements: str) -> list[Clausula]:
    return [
        Clausula(m.group(1), m.group(2), m.group(3).strip().strip("`"))
        for m in _CLAUSULA.finditer(requirements)
    ]


def leer_corrida(texto: str, feature: str) -> tuple[dict[str, list[PasoDemo]], str, str]:
    """Pasos del guion por cláusula, y la versión mostrada que imprimió al arrancar."""
    version = _VERSION_CORRIDA.search(texto)
    if version is None:
        raise NoCumple(
            "la corrida no tiene la «Versión mostrada»: el guion tiene que correr con --gate3"
        )
    if not _FIN_CORRIDA.search(texto):
        raise NoCumple("la corrida no terminó: falta el resumen final del guion")
    por_clausula: dict[str, list[PasoDemo]] = {}
    numero, titulo = 0, ""
    for linea in texto.splitlines():
        if m := _PASO.match(linea):
            numero, titulo = int(m.group(1)), m.group(2)
            continue
        cumple = _CUMPLE.match(linea)
        falla = _NO_CUMPLE.match(linea)
        if not numero or not (cumple or falla):
            continue
        citadas = (cumple or falla).group(1)  # type: ignore[union-attr]
        for cita in (c.strip() for c in citadas.split(",")):
            req = cita.removeprefix(f"{feature}:")
            por_clausula.setdefault(req, []).append(PasoDemo(numero, titulo, cumple is not None))
    return por_clausula, version.group(1), version.group(2)


def trazabilidad_gate2(reporte: Path) -> tuple[dict[str, dict[str, Any]], int]:
    """La trazabilidad del reporte aprobado, por cláusula, y su intento."""
    datos = json.loads(reporte.read_text(encoding="utf-8"))
    trazas = {
        str(t.get("req_id")): t
        for t in datos.get("requirements_traceability") or []
        if isinstance(t, dict)
    }
    intento = re.search(r"attempt-(\d+)-", reporte.parent.name)
    return trazas, int(intento.group(1)) if intento else 0


def _secciones(texto: str) -> dict[int, tuple[int, int]]:
    """Inicio y fin de cada sección `## N.` del recibo."""
    marcas = [(int(m.group(1)), m.start()) for m in _SECCION.finditer(texto)]
    return {
        n: (inicio, marcas[i + 1][1] if i + 1 < len(marcas) else len(texto))
        for i, (n, inicio) in enumerate(marcas)
    }


def _aviso_inicial(texto: str) -> tuple[int, int] | None:
    """El bloque `>` entre el título y la sección 1, si tiene marcadores (aviso de la plantilla)."""
    lineas = texto.splitlines(keepends=True)
    inicio = fin = None
    posicion = 0
    for linea in lineas:
        if linea.startswith("## "):
            break
        if linea.startswith(">"):
            inicio = posicion if inicio is None else inicio
            fin = posicion + len(linea)
        elif inicio is not None and linea.strip():
            break
        posicion += len(linea)
    if inicio is None or fin is None or not _MARCADOR.search(texto[inicio:fin]):
        return None
    return inicio, fin


# --- comprobaciones previas ---------------------------------------------------------------------


@dataclass(frozen=True)
class Contexto:
    feature: str
    ref: str
    recibo: Path
    texto: str
    corrida_sha256: str
    clausulas: list[Clausula]
    demo: dict[str, list[PasoDemo]]
    gate2: dict[str, dict[str, Any]]
    intento: int
    firmantes: list[str]


def preparar(feature: str, recibo: Path, corrida: Path) -> Contexto:
    try:
        gate3 = verificar_gate3(feature)
        firmantes = firmantes_gate3()
    except (PreviewError, ConfigError) as exc:
        raise NoCumple(str(exc)) from None
    spec = find_spec(feature)
    if spec is None:
        raise NoCumple(f"no existe la spec de {feature}")
    lifecycle = load_yaml(spec / "feature-meta.yaml").get("lifecycle") or {}
    try:
        reporte = validar_reporte_gate2_aprobado(spec, lifecycle, feature)
    except RegistroError as exc:
        raise NoCumple(str(exc)) from None
    if not recibo.is_file():
        raise NoCumple(f"no existe el recibo {recibo}")
    if not os.access(recibo, os.W_OK):
        raise NoCumple(
            "el recibo es de solo lectura: ya se completó (un recibo firmado no se edita)"
        )
    if not corrida.is_file():
        raise NoCumple(f"no existe la corrida {corrida}")
    texto = recibo.read_text(encoding="utf-8")
    datos_corrida = corrida.read_bytes()
    demo, evaluado_corrida, head_corrida = leer_corrida(
        datos_corrida.decode("utf-8", errors="replace"), feature
    )
    _exigir_version(texto, gate3.evaluado, gate3.head, evaluado_corrida, head_corrida)
    _exigir_estructura(texto)
    corrida_sha256 = hashlib.sha256(datos_corrida).hexdigest()
    _exigir_seccion_1(texto, corrida_sha256)
    ref = m.group(1) if (m := _REFERENCIA.search(texto)) else ""
    if not ref:
        raise NoCumple(
            "el título del recibo no tiene su referencia (`# Recibo UAT — `FEAT` — `REF``)"
        )
    trazas, intento = trazabilidad_gate2(reporte)
    contrato = clausulas((spec / "requirements.md").read_text(encoding="utf-8"))
    if not contrato:
        raise NoCumple("requirements.md no tiene cláusulas con la forma - **`REQ-…` (Patrón)**: …")
    return Contexto(
        feature=feature,
        ref=ref,
        recibo=recibo,
        texto=texto,
        corrida_sha256=corrida_sha256,
        clausulas=contrato,
        demo=demo,
        gate2=trazas,
        intento=intento,
        firmantes=firmantes,
    )


def _exigir_version(
    texto: str, evaluado: str, head: str, evaluado_corrida: str, head_corrida: str
) -> None:
    del_recibo = (
        m.group(1) if (m := _COMMIT_EVALUADO.search(texto)) else "",
        m.group(1) if (m := _HEAD_MOSTRADO.search(texto)) else "",
    )
    if del_recibo != (evaluado, head):
        raise NoCumple(
            f"la «Versión mostrada» del recibo ({del_recibo[0][:12] or '—'} · "
            f"{del_recibo[1][:12] or '—'}) no es la de este clon ({evaluado[:12]} · {head[:12]}): "
            "hubo un push después de preparar la sección 1, o el recibo es de otra sesión"
        )
    if (evaluado_corrida, head_corrida) != (evaluado, head):
        raise NoCumple(
            f"la corrida mostró {evaluado_corrida[:12]} · {head_corrida[:12]}, no lo de este clon "
            f"({evaluado[:12]} · {head[:12]})"
        )
    if not _PERFIL.search(texto):
        raise NoCumple("falta «Perfil:» en la Versión mostrada del recibo")


def _exigir_estructura(texto: str) -> None:
    secciones = _secciones(texto)
    faltan = [n for n in (1, 2, 3, 4) if n not in secciones]
    if faltan:
        raise NoCumple(f"el recibo no tiene las secciones {faltan} de la plantilla")
    inicio, fin = secciones[2]
    if not re.search(r"^\|\s*Cláusula\s*\|", texto[inicio:fin], re.M):
        raise NoCumple("la sección 2 del recibo no tiene la tabla «| Cláusula | Acepta | … |»")
    inicio, fin = secciones[4]
    if not re.search(r"^\|\s*Rol\s*\|", texto[inicio:fin], re.M):
        raise NoCumple("la sección 4 del recibo no tiene la tabla «| Rol | Forma | Firma | … |»")
    tres = texto[slice(*secciones[3])]
    if not (_COMPLETADO.search(tres) and _RESULTADO.search(tres)):
        raise NoCumple("la sección 3 del recibo no tiene «Completado por:» y «Resultado:»")
    if not _MARCADOR.search(texto[secciones[2][0] :]):
        raise NoCumple("las secciones 2 a 4 ya están completas: el recibo ya se completó")


def _exigir_seccion_1(texto: str, corrida_sha256: str) -> None:
    """La sección 1 la prepara el agente; acá solo se completan fecha, corrida y ambiente."""
    aviso = _aviso_inicial(texto)
    inicio = aviso[1] if aviso else 0
    pendientes = []
    for linea in texto[inicio : _secciones(texto)[2][0]].splitlines():
        marcadores = _MARCADOR.findall(linea)
        if not marcadores:
            if linea.startswith("| Guion |") and corrida_sha256 not in linea:
                raise NoCumple(
                    "el recibo ya tiene un SHA-256 de la corrida y no es el de este archivo"
                )
            continue
        if linea.startswith("| Guion |"):
            marcadores = marcadores[:-1]  # el último es el SHA-256 de la corrida
        elif linea.startswith(("| Fecha de la sesión |", "Ambiente:")):
            marcadores = []
        pendientes += marcadores
    if pendientes:
        raise NoCumple(
            "la sección 1 del recibo tiene campos sin completar "
            f"({', '.join(pendientes[:5])}): la prepara el agente antes de la sesión"
        )


# --- la sesión ----------------------------------------------------------------------------------


def _texto_libre(valor: str) -> str:
    """Una celda de tabla: sin `|`, sin marcadores `<…>` ni saltos de línea."""
    limpio = " ".join(valor.replace("|", "/").replace("<", "(").replace(">", ")").split())
    return limpio[:_MAX_TEXTO]


def _si_no(preguntar: Preguntar, pregunta: str) -> bool:
    while True:
        valor = preguntar(f"{pregunta} [s/n]: ").strip().lower()
        if valor in {"s", "si", "sí"}:
            return True
        if valor in {"n", "no"}:
            return False


def _no_vacio(preguntar: Preguntar, pregunta: str) -> str:
    while True:
        if valor := _texto_libre(preguntar(pregunta)):
            return valor


def _mostrar_clausula(ctx: Contexto, i: int, c: Clausula, escribir: Escribir) -> list[str]:
    """Imprime la cláusula y su evidencia; devuelve las alertas que hay que confirmar."""
    alertas = []
    escribir("─" * 78)
    escribir(f"Cláusula {i} de {len(ctx.clausulas)} · {c.req} ({c.patron})")
    escribir(f"  {c.texto}\n")
    pasos = ctx.demo.get(c.req, [])
    if pasos:
        escribir("En la demo:")
        for p in pasos:
            escribir(f"  {'✔' if p.cumple else '✘ NO CUMPLE'} Paso {p.numero} — {p.titulo}")
            if not p.cumple:
                alertas.append(f"el paso {p.numero} de la demo dio NO CUMPLE")
    else:
        escribir("En la demo: no se ve. Se acepta sobre el reporte del Gate 2.")
    traza = ctx.gate2.get(c.req)
    if traza is None:
        escribir(f"Gate 2 (intento {ctx.intento}): el reporte no traza esta cláusula.")
        alertas.append("el reporte del Gate 2 no traza esta cláusula")
    else:
        tests = [str(t) for t in traza.get("test_refs") or []]
        estado = str(traza.get("status") or "?")
        escribir(f"Gate 2 (intento {ctx.intento}): {estado} · {len(tests)} tests")
        for ref in tests[:_TESTS_A_MOSTRAR]:
            escribir(f"  - {ref}")
        if len(tests) > _TESTS_A_MOSTRAR:
            escribir(f"  … y {len(tests) - _TESTS_A_MOSTRAR} más (validation-report.md)")
        brecha = str(traza.get("gap_description") or "").strip()
        if brecha and brecha not in {"—", "-"}:
            escribir(f"  Brecha: {brecha}")
        if estado != "VERIFIED":
            alertas.append(f"el Gate 2 la dejó en {estado}")
    return alertas


def preguntar_clausulas(
    ctx: Contexto, preguntar: Preguntar, escribir: Escribir
) -> dict[str, Respuesta]:
    respuestas: dict[str, Respuesta] = {}
    for i, c in enumerate(ctx.clausulas, 1):
        alertas = _mostrar_clausula(ctx, i, c, escribir)
        acepta = _si_no(preguntar, f"\n¿Acepta {c.req}?")
        if acepta and alertas:
            escribir(f"  Atención: {'; '.join(alertas)}.")
            acepta = _si_no(preguntar, f"  ¿Confirmás Sí en {c.req}?")
        if acepta:
            observacion = _texto_libre(preguntar("Observaciones (Enter si no hay): "))
        else:
            observacion = _no_vacio(preguntar, "Qué esperabas (va a Observaciones): ")
        respuestas[c.req] = Respuesta(acepta, observacion)
    return respuestas


def _fila_de_firma(texto: str, rol: str) -> list[str]:
    for linea in texto.splitlines():
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if linea.lstrip().startswith("|") and celdas and celdas[0] == rol:
            return (celdas[1:] + [""] * 4)[:4]
    return ["", "", "", ""]


def preguntar_firmas(
    ctx: Contexto, preguntar: Preguntar, escribir: Escribir
) -> list[tuple[str, str, str, str]]:
    """Forma, nombre y observaciones de cada rol de `gate3_firmantes`."""
    escribir("─" * 78)
    escribir("Firmas (sección 4). Los nombres quedan en el recibo, fuera del repositorio.")
    arquitecto = _no_vacio(preguntar, f"Nombre de quien firma como {ARQUITECTO}: ")
    filas = []
    for rol in ctx.firmantes:
        forma, _, _, observacion = _fila_de_firma(ctx.texto, rol)
        if rol == ARQUITECTO:
            sin_marcas = "" if _MARCADOR.search(observacion) else observacion
            filas.append((rol, "REAL", arquitecto, sin_marcas))
            continue
        forma = forma.upper()
        if forma not in {"REAL", "DELEGADA"}:
            delegada = _si_no(preguntar, f"¿El {ARQUITECTO} firma por «{rol}» (delegada)?")
            forma = "DELEGADA" if delegada else "REAL"
        if forma == "DELEGADA":
            nombre = arquitecto
            if _MARCADOR.search(observacion) or not observacion:
                observacion = _no_vacio(preguntar, f"Evidencia de la delegación de «{rol}»: ")
        else:
            nombre = _no_vacio(preguntar, f"Nombre de quien firma como «{rol}»: ")
            observacion = "" if _MARCADOR.search(observacion) else observacion
        filas.append((rol, forma, nombre, observacion))
    return filas


def _preguntar_fecha(ctx: Contexto, preguntar: Preguntar, hoy: date) -> str:
    fila = next(
        (ln for ln in ctx.texto.splitlines() if ln.startswith("| Fecha de la sesión |")), ""
    )
    if fila and not _MARCADOR.search(fila):
        encontrada = re.search(r"\d{4}-\d{2}-\d{2}", fila)
        if encontrada:
            return encontrada.group(0)
    while True:
        valor = preguntar(f"Fecha de la sesión [{hoy.isoformat()}]: ").strip() or hoy.isoformat()
        try:
            return date.fromisoformat(valor).isoformat()
        except ValueError:
            continue


def _preguntar_ambiente(ctx: Contexto, preguntar: Preguntar, escribir: Escribir) -> str:
    actual = m.group(1) if (m := _AMBIENTE.search(ctx.texto)) else ""
    if actual and not _MARCADOR.search(actual):
        return actual
    escribir("Ambiente de la sesión:")
    for i, ambiente in enumerate(AMBIENTES, 1):
        escribir(f"  {i}. {ambiente}")
    escribir(f"  {len(AMBIENTES) + 1}. otro")
    while True:
        valor = preguntar("Elegí un número: ").strip()
        if valor.isdigit() and 1 <= int(valor) <= len(AMBIENTES):
            return AMBIENTES[int(valor) - 1]
        if valor == str(len(AMBIENTES) + 1):
            return _no_vacio(preguntar, "Describí el ambiente: ")


# --- escritura ----------------------------------------------------------------------------------


def _reemplazar_tabla(texto: str, seccion: int, encabezado: str, filas: list[str]) -> str:
    inicio, fin = _secciones(texto)[seccion]
    lineas = texto[inicio:fin].splitlines(keepends=True)
    salida, i = [], 0
    while i < len(lineas):
        salida.append(lineas[i])
        if re.match(rf"^\|\s*{encabezado}\s*\|", lineas[i]) and i + 1 < len(lineas):
            salida.append(lineas[i + 1])  # separador
            i += 2
            while i < len(lineas) and lineas[i].lstrip().startswith("|"):
                i += 1
            salida.extend(f"{fila}\n" for fila in filas)
            continue
        i += 1
    return texto[:inicio] + "".join(salida) + texto[fin:]


def _fila(*celdas: str) -> str:
    return "|" + "|".join(f" {c} " if c else " " for c in celdas) + "|"


def completar(
    ctx: Contexto,
    respuestas: dict[str, Respuesta],
    fecha: str,
    ambiente: str,
    firmas: list[tuple[str, str, str, str]],
) -> str:
    texto = ctx.texto
    aviso = _aviso_inicial(texto)
    if aviso:
        texto = texto[: aviso[0]] + texto[aviso[1] :].lstrip("\n")
    lineas = []
    for linea in texto.splitlines(keepends=True):
        if linea.startswith("| Guion |") and (marcas := _MARCADOR.findall(linea)):
            pos = linea.rfind(marcas[-1])
            linea = linea[:pos] + ctx.corrida_sha256 + linea[pos + len(marcas[-1]) :]
        elif linea.startswith("| Fecha de la sesión |") and _MARCADOR.search(linea):
            linea = _MARCADOR.sub(fecha, linea, count=1)
        elif linea.startswith("Ambiente:"):
            linea = f"Ambiente: {ambiente}\n"
        lineas.append(linea)
    texto = "".join(lineas)
    filas = [
        _fila(
            f"`{c.req}`",
            "Sí" if respuestas[c.req].acepta else "No",
            respuestas[c.req].observacion,
        )
        for c in ctx.clausulas
    ]
    texto = _reemplazar_tabla(texto, 2, "Cláusula", filas)
    aceptada = all(r.acepta for r in respuestas.values())
    texto = _COMPLETADO.sub("Completado por: persona", texto, count=1)
    texto = _RESULTADO.sub(f"Resultado: {'ACEPTADA' if aceptada else 'RECHAZADA'}", texto, count=1)
    renglones = [_fila(r, f, n, fecha, o) for r, f, n, o in firmas]
    return _reemplazar_tabla(texto, 4, "Rol", renglones)


def _slug(rol: str) -> str:
    plano = unicodedata.normalize("NFKD", rol).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plano.lower()).strip("-") or "rol"


def proximos_pasos(
    ctx: Contexto, firmas: list[tuple[str, str, str, str]], aceptada: bool
) -> list[str]:
    recibo = str(ctx.recibo)
    reales = [(r, f"{recibo}.{_slug(r)}.sig") for r, forma, _, _ in firmas if forma == "REAL"]
    archivo = dict(reales)
    try:
        con_firmas = bool(recibos_gate3().firmas)
    except ConfigError:
        con_firmas = False
    lineas = ["Siguiente (lo hace la persona):"]
    if con_firmas:
        lineas.append("  1. Cada titular firma el recibo con su clave (te pide la frase de paso):")
        for rol, sig in reales:
            lineas.append(f"     # {rol}")
            lineas.append(
                f'     ssh-keygen -Y sign -f <clave de {rol}> -n sfgf-uat < "{recibo}" > "{sig}"'
            )
    else:
        lineas.append("  1. Cada rol firma el recibo en el sistema de documentos.")
    comando = [
        "uv run python -m scripts.showcase.registrar_aceptacion",
        f"--feature {ctx.feature} --recibo-ref {ctx.ref}",
        f'--recibo "{recibo}"',
    ]
    for rol, forma, _, observacion in firmas:
        if forma == "DELEGADA":
            comando.append(f'--en-nombre-de "{rol}" --evidencia "{observacion}"')
    if con_firmas:
        for rol, forma, _, _ in firmas:
            sig = archivo[ARQUITECTO] if forma == "DELEGADA" else archivo[rol]
            comando.append(f'--firma "{rol}={sig}"')
    if not aceptada:
        comando.append("--rechazada")
    lineas.append("  2. Registrá la aceptación desde la raíz del clon:")
    lineas.append("     " + " \\\n       ".join(comando))
    return lineas


def sesion(
    feature: str,
    recibo: Path,
    corrida: Path,
    *,
    preguntar: Preguntar,
    escribir: Escribir,
    hoy: date,
) -> int:
    try:
        ctx = preparar(feature, recibo, corrida)
    except NoCumple as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    escribir(f"Gate 3 de {feature} · recibo {ctx.ref} · {len(ctx.clausulas)} cláusulas")
    escribir("Respondé vos cada cláusula: este comando escribe tus respuestas en el recibo.\n")
    try:
        respuestas = preguntar_clausulas(ctx, preguntar, escribir)
        escribir("─" * 78)
        fecha = _preguntar_fecha(ctx, preguntar, hoy)
        ambiente = _texto_libre(_preguntar_ambiente(ctx, preguntar, escribir))
        firmas = preguntar_firmas(ctx, preguntar, escribir)
        aceptada = all(r.acepta for r in respuestas.values())
        resultado = "ACEPTADA" if aceptada else "RECHAZADA"
        escribir("─" * 78)
        escribir(f"Resumen: {sum(r.acepta for r in respuestas.values())} de {len(respuestas)} Sí.")
        for req, r in respuestas.items():
            if not r.acepta:
                escribir(f"  No · {req}: {r.observacion}")
        escribir(f"Resultado: {resultado} · Ambiente: {ambiente} · Fecha: {fecha}")
        nuevo = completar(ctx, respuestas, fecha, ambiente, firmas)
        pendientes = _MARCADOR.findall(nuevo)
        if pendientes:
            raise NoCumple(f"quedarían campos sin completar: {', '.join(pendientes[:5])}")
        if "simulad" in nuevo.lower():
            escribir(
                "Atención: el recibo dice «simulad…»; registrar_aceptacion lo marca como simulado "
                "y la Feature no llega a RELEASED."
            )
        confirmacion = preguntar(f"Para guardar el recibo, escribí {resultado}: ").strip()
        if confirmacion != resultado:
            raise Cancelado
    except Cancelado:
        escribir("Cancelado: el recibo no se modificó.")
        return 1
    except NoCumple as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        escribir("\nCancelado: el recibo no se modificó.")
        return 1
    temporal = recibo.with_name(f".{recibo.name}.tmp")
    temporal.write_text(nuevo, encoding="utf-8")
    temporal.replace(recibo)
    recibo.chmod(0o444)
    digest = hashlib.sha256(nuevo.encode("utf-8")).hexdigest()
    escribir(f"\nRecibo completo y de solo lectura: {recibo}")
    escribir(f"SHA-256: {digest}")
    for linea in proximos_pasos(ctx, firmas, aceptada):
        escribir(linea)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Aceptación del Gate 3 cláusula por cláusula (la opera una persona)."
    )
    parser.add_argument("--feature", required=True, help="FEAT-XXX en CLIENT_SHOWCASE")
    parser.add_argument("--recibo", required=True, type=Path, help="recibo UAT, fuera del repo")
    parser.add_argument("--corrida", required=True, type=Path, help="salida del guion --gate3")
    args = parser.parse_args(argv)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print(
            "error: la aceptación la responde una persona en su terminal; este comando no acepta "
            "respuestas por una tubería ni lo ejecuta un agente (steering gates-humanos)",
            file=sys.stderr,
        )
        return 2
    return sesion(
        args.feature,
        args.recibo.resolve(),
        args.corrida.resolve(),
        preguntar=input,
        escribir=print,
        hoy=date.today(),
    )


if __name__ == "__main__":
    raise SystemExit(main())
