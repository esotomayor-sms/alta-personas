"""Firma del Gate 1 (Spec Readiness) en un solo paso.

Uso (un rol por corrida, o los dos si la política lo permite):
    python -m scripts.sfgf.sign_gate1 --feature FEAT-002 --cliente
    python -m scripts.sfgf.sign_gate1 --feature FEAT-002 --arquitecto
    python -m scripts.sfgf.sign_gate1 --feature FEAT-002        # re-evalúa y aprueba si ya está
    # modo delegado: el arquitecto firma por un cliente que no tiene cuenta
    python -m scripts.sfgf.sign_gate1 --feature FEAT-002 --cliente \\
        --en-nombre-de "Nombre Apellido" --evidencia "mail del 2026-12-01"

Quién firma no se escribe: sale de la identidad de quien ejecuta (`GITHUB_ACTOR`, `gh` autenticado
o, sin verificar, `git config user.name`; ver `identidad.py`). Registra esa identidad y la hora
(UTC) en `feature-meta.yaml`. La Feature se aprueba cuando están las dos firmas y el análisis de
requisitos está al día: entonces se guarda el hash del contrato, se pasa a `SPEC_APPROVED` y se
regenera el mapa de Features, que el CI exige actualizado.

El análisis es el archivo `analisis-requisitos.md` que escribe `registrar_analisis`. Solo vale si
el hash que contiene es el de `requirements.md` y no quedan hallazgos abiertos: un cambio
posterior lo invalida.
La auditoría spec-only es **opcional** y nunca bloquea la firma. Si hay un `auditoria-spec.md`
(lo escribe `registrar_auditoria_spec`) y no está en verde, se avisa para que quien firma lo sepa.

Antes de escribir nada valida:
- la Feature está en `SPECIFYING`;
- el contrato pasa `lint_spec`;
- la versión del encabezado de `requirements.md` coincide con `spec_version` del meta;
- ninguna firma existente se pisa;
- se cumple el modo de firma de `gate1_modo` en `[tool.sfgf]`:
  - `estricto` (por defecto): cliente y arquitecto son dos cuentas distintas;
  - `delegado`: igual, pero el arquitecto puede firmar por un cliente sin cuenta con
    `--en-nombre-de` y `--evidencia`. Se registran quién delegó y la evidencia, que el sistema no
    puede comprobar: es una declaración de quien firma.
  Un valor desconocido no firma. No hay un modo que deje a una persona cumplir los dos roles sin
  delegar. El mismo `gate1_modo` habilita la delegación del Gate 3 (`registrar_aceptacion`).
  Una firma que dice `SIMULADO` no llega a `RELEASED` (`release_errors`; ver docs/08 §3).

La firma es una declaración de la cuenta que ejecuta el comando, no una firma criptográfica.
Salida: 0 = registrado, 1 = no se puede firmar, 2 = error de uso.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
import unicodedata
from pathlib import Path

from .auditoria_spec import ARCHIVO as ARCHIVO_AUDITORIA
from .auditoria_spec import estado_auditoria
from .config import ConfigError, leer_config
from .contrato import cargar
from .gen_feature_map import MapaError, regenerar
from .helpers import find_spec, load_yaml, repo_root, write_yaml
from .identidad import resolver
from .lint_spec import revisar
from .record_freeze import sha256
from .registrar_analisis import ARCHIVO as ARCHIVO_ANALISIS

_VERSION = re.compile(r"\*\*Versi[oó]n\*\*:\s*`(\d+\.\d+\.\d+)`")
_SHA = re.compile(r"\*\*requirements_sha256\*\*:\s*`([0-9a-f]{64})`")
_ABIERTOS = re.compile(r"\*\*Hallazgos abiertos\*\*:\s*(\d+)")
_SIN_VERIFICAR = " (sin verificar)"
_MODOS = ("estricto", "delegado")
_MAX_NOMBRE = 120
_MAX_EVIDENCIA = 300
_ROLES = (
    ("cliente", "client_approved", "client_approver", "client_approved_at"),
    ("arquitecto", "architect_approved", "architect_approver", "architect_approved_at"),
)


def _ahora() -> str:
    return dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _modo() -> str:
    """Modo de firma del producto. Por defecto `estricto`: lo seguro es la regla activa.

    Lanza `ConfigError` ante un valor que no es un modo conocido: no se firma con una política que
    no se entiende.
    """
    try:
        config = leer_config()
    except ConfigError:
        return "estricto"
    declarado = config.get("gate1_modo", "estricto")
    if declarado not in _MODOS:
        raise ConfigError(
            f"gate1_modo = {declarado!r} no es un modo de firma; los valores son "
            + ", ".join(_MODOS)
        )
    return declarado


def _texto(valor: str, campo: str, maximo: int) -> str:
    """Texto de una sola línea, sin caracteres de control y acotado: va a `feature-meta.yaml`."""
    limpio = valor.strip()
    if not limpio:
        raise ValueError(f"{campo} no puede estar vacío")
    if len(limpio) > maximo:
        raise ValueError(f"{campo} supera los {maximo} caracteres")
    if any(unicodedata.category(c) == "Cc" for c in limpio):
        raise ValueError(f"{campo} no puede tener saltos de línea ni caracteres de control")
    return limpio


def _persona(aprobador: object) -> str:
    return str(aprobador).removesuffix(_SIN_VERIFICAR).strip().casefold()


def _estado_analisis(spec: Path) -> tuple[bool, str]:
    """¿El análisis de requisitos habilita el Gate 1? Y, si no, por qué."""
    ruta = spec / ARCHIVO_ANALISIS
    if not ruta.is_file():
        return False, (
            f"falta {ARCHIVO_ANALISIS}: registralo con "
            "`python -m scripts.sfgf.registrar_analisis` después de analizar los requisitos"
        )
    texto = ruta.read_text(encoding="utf-8", errors="replace")
    sha, abiertos = _SHA.search(texto), _ABIERTOS.search(texto)
    if sha is None or abiertos is None:
        return False, f"{ARCHIVO_ANALISIS} está ilegible: volvé a registrarlo"
    if sha.group(1) != sha256(spec / "requirements.md"):
        return False, (
            f"el análisis es de otra versión del contrato (el hash de {ARCHIVO_ANALISIS} no es el "
            "de requirements.md): volvé a analizar y registrar"
        )
    if int(abiertos.group(1)):
        return False, f"el análisis deja {abiertos.group(1)} hallazgo(s) abierto(s)"
    return True, ""


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    parser.add_argument("--cliente", action="store_true", help="firmar como cliente")
    parser.add_argument("--arquitecto", action="store_true", help="firmar como arquitecto")
    parser.add_argument(
        "--en-nombre-de", help="modo delegado: nombre del cliente por quien firma el arquitecto"
    )
    parser.add_argument("--evidencia", help="modo delegado: dónde consta la conformidad")
    args = parser.parse_args()
    if (args.en_nombre_de is None) != (args.evidencia is None):
        parser.error("--en-nombre-de y --evidencia van juntos")
    if args.en_nombre_de is not None and not args.cliente:
        parser.error("--en-nombre-de solo se usa con --cliente")
    roles = {"cliente": args.cliente, "arquitecto": args.arquitecto}
    try:
        modo = _modo()
    except ConfigError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    delegacion: tuple[str, str] | None = None
    if args.en_nombre_de is not None:
        if modo != "delegado":
            print(
                f'error: firmar por otra persona exige `gate1_modo = "delegado"` en [tool.sfgf] '
                f"(hoy es {modo})",
                file=sys.stderr,
            )
            return 1
        try:
            delegacion = (
                _texto(args.en_nombre_de, "el nombre del cliente", _MAX_NOMBRE),
                _texto(args.evidencia, "la evidencia", _MAX_EVIDENCIA),
            )
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    meta_path = spec / "feature-meta.yaml"
    meta = load_yaml(meta_path)
    lifecycle = meta.setdefault("lifecycle", {})
    estado = lifecycle.get("status")
    if estado != "SPECIFYING":
        print(
            f"error: {args.feature} está en {estado}; el Gate 1 se firma en SPECIFYING",
            file=sys.stderr,
        )
        return 1

    errores = revisar(cargar(spec), repo_root())
    if errores:
        print(
            f"error: el contrato de {args.feature} no pasa lint_spec:\n- " + "\n- ".join(errores),
            file=sys.stderr,
        )
        return 1

    coincidencia = _VERSION.search((spec / "requirements.md").read_text(encoding="utf-8"))
    if coincidencia is None:
        print(
            "error: requirements.md no declara su versión (línea `**Versión**: `X.Y.Z``)",
            file=sys.stderr,
        )
        return 1
    declarada, en_meta = coincidencia.group(1), str(lifecycle.get("spec_version"))
    if declarada != en_meta:
        print(
            f"error: requirements.md declara la versión {declarada} pero feature-meta.yaml "
            f"tiene spec_version {en_meta}: igualalas antes de firmar",
            file=sys.stderr,
        )
        return 1

    firma = lifecycle.setdefault("gate_1_spec_signoff", {})
    firmando = [rol for rol, _, _, _ in _ROLES if roles[rol]]
    identidad = None
    if firmando:
        identidad = resolver()
        if identidad is None:
            print(
                "error: no se pudo determinar tu identidad: definí GITHUB_ACTOR, autenticá `gh` "
                "(`gh auth login`) o configurá `git config user.name`",
                file=sys.stderr,
            )
            return 1
    for rol, aprobado, aprobador, _ in _ROLES:
        if roles[rol] and firma.get(aprobado):
            print(
                f"error: el {rol} ya firmó ({firma.get(aprobador)}): una firma no se pisa; "
                "corregirla exige una nueva versión de la spec",
                file=sys.stderr,
            )
            return 1
    if identidad is not None and delegacion is not None:
        # El arquitecto firma por un cliente que es otra persona: ni quien ejecuta ni el
        # arquitecto que ya firmó pueden ser ese cliente.
        cliente = _persona(delegacion[0])
        arquitecto = _persona(firma.get("architect_approver")) if not roles["arquitecto"] else ""
        if cliente in {identidad.nombre.casefold(), arquitecto}:
            print(
                "error: cliente y arquitecto tienen que ser dos personas distintas "
                f"({delegacion[0]} coincide con quien firma el rol de arquitecto)",
                file=sys.stderr,
            )
            return 1
    elif identidad is not None:
        yo = identidad.nombre.casefold()
        otros = [
            _persona(firma.get(aprobador))
            for rol, aprobado, aprobador, _ in _ROLES
            if firma.get(aprobado) and not roles[rol]
        ]
        if len(firmando) == 2 or yo in otros:
            print(
                "error: cliente y arquitecto tienen que ser dos personas distintas "
                f"({identidad.nombre} ya firmó el otro rol o intenta firmar los dos); "
                '`gate1_modo = "delegado"` en [tool.sfgf] permite que el arquitecto firme por un '
                "cliente sin cuenta, con `--en-nombre-de` y `--evidencia`",
                file=sys.stderr,
            )
            return 1

    ahora = _ahora()
    for rol, aprobado, aprobador, cuando in _ROLES:
        if roles[rol] and identidad is not None:
            firma[aprobado] = True
            firma[aprobador] = identidad.para_firma()
            firma[cuando] = ahora
            if rol == "cliente" and delegacion is not None:
                firma[aprobador] = delegacion[0]
                firma["client_delegated_by"] = identidad.para_firma()
                firma["client_evidence"] = delegacion[1]
    if identidad is not None:
        firma["mode"] = modo

    analisis_ok, motivo = _estado_analisis(spec)
    if analisis_ok:
        lifecycle["ears_analysis_clean"] = True
    faltan = [rol for rol, aprobado, _, _ in _ROLES if not firma.get(aprobado)]
    if not analisis_ok:
        faltan.append(f"análisis de requisitos ({motivo})")
    aprobada = not faltan
    if aprobada:
        lifecycle["requirements_sha256"] = sha256(spec / "requirements.md")
        lifecycle["status"] = "SPEC_APPROVED"
    write_yaml(meta_path, meta)
    try:
        regenerar()
    except MapaError as exc:
        print(
            f"error: la firma quedó registrada pero el mapa no se regeneró: {exc}", file=sys.stderr
        )
        return 1

    for rol in firmando:
        print(
            f"[gate1] {args.feature}: firma de {rol} registrada ({firma_de(firma, rol)}, {ahora})"
        )
    auditoria_ok, motivo_auditoria = estado_auditoria(spec)
    if not auditoria_ok and (spec / ARCHIVO_AUDITORIA).is_file():
        print(
            f"[gate1] aviso: la auditoría spec-only registrada no está en verde "
            f"(opcional, no bloquea): {motivo_auditoria}"
        )
    if aprobada:
        print(f"[gate1] {args.feature} → SPEC_APPROVED (versión {declarada}, contrato congelado)")
        print(
            "Siguiente paso: commitear (el mapa de Features ya está regenerado) y, tras mergear a "
            "la rama principal, `uv run python -m scripts.sfgf.create_worktree "
            f"--feature {args.feature}`."
        )
    else:
        print(f"[gate1] {args.feature} sigue en SPECIFYING; falta: {'; '.join(faltan)}")
    return 0


def firma_de(firma: dict[str, object], rol: str) -> str:
    campo = "client_approver" if rol == "cliente" else "architect_approver"
    return str(firma.get(campo))


if __name__ == "__main__":
    raise SystemExit(main())
