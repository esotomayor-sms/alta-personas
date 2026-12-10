"""Verifica en CI el resultado del Gate 2 registrado en el repositorio.

Uso (en `gate.yml`, cuando `gate_scope` informa `resultado_registrado=true`):
    python -m scripts.sfgf.verificar_gate2 --feature FEAT-002

Un commit que solo registra el resultado (`registrar_gate2`) no vuelve a llamar al modelo: se
comprueba que lo registrado sea auténtico. Es de solo lectura y falla cerrado:
1. hay un registro del Gate 2 en `feature-meta.yaml`;
2. el commit evaluado es ancestro de HEAD y lo posterior toca solo archivos de resultado;
3. el reporte guardado en el repo es, byte a byte, el artefacto `gate-report` de una corrida de
   `gate.yml` sobre ese commit: lo guarda GitHub, no el autor del PR, así que editar
   `feature-meta.yaml` o el reporte a mano no pasa;
4. el reporte es del commit y de la Feature, y su veredicto es el del meta;
5. el veredicto es APPROVED.
Necesita `gh` con `GH_TOKEN` y permiso `actions: read`. Salida: 0 = vigente, 1 = no vale,
2 = error de uso.
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from .gate2_registro import (
    VEREDICTOS,
    RegistroError,
    bloque_del_gate_2,
    corridas_del_gate,
    descargar_artefacto,
    exigir_codigo_evaluado,
    leer_reporte,
)
from .helpers import find_spec, repo_root


def _verificar(feature: str) -> str:
    spec, _, bloque = bloque_del_gate_2(feature)
    evaluado = str(bloque.get("last_evaluated_commit") or "")
    veredicto = bloque.get("verdict")
    ruta = str(bloque.get("last_report_path") or "")
    if not evaluado or veredicto not in VEREDICTOS or not ruta:
        raise RegistroError(
            f"no hay un registro del Gate 2 en feature-meta.yaml de {feature}: corré "
            "`registrar_gate2` y empujá ese commit"
        )
    exigir_codigo_evaluado(evaluado, spec, feature)
    archivo = repo_root() / ruta
    try:
        guardado = archivo.read_bytes()
    except OSError as exc:
        raise RegistroError(
            f"no se pudo leer el reporte registrado {ruta}: {exc.strerror}"
        ) from exc

    corridas = corridas_del_gate(evaluado)
    if not corridas:
        raise RegistroError(
            f"no hay corridas del Gate 2 para el commit evaluado {evaluado[:12]}: el resultado "
            "registrado no se puede comprobar"
        )
    coincidente = None
    with tempfile.TemporaryDirectory(prefix="sfgf-verificar-") as tmp:
        for corrida in corridas:
            try:
                carpeta = descargar_artefacto(corrida, Path(tmp) / str(corrida))
            except RegistroError:
                continue  # cancelada o sin artefacto: se prueba la siguiente
            if (carpeta / "validation-report.json").read_bytes() == guardado:
                coincidente = corrida
                break
    if coincidente is None:
        raise RegistroError(
            f"ningún artefacto {'gate-report'} de las corridas del commit {evaluado[:12]} coincide "
            f"con {ruta}: el reporte registrado no es el que emitió el Gatekeeper"
        )

    reporte = leer_reporte(guardado, feature)
    if reporte["evaluated_commit"] != evaluado:
        raise RegistroError(
            f"el reporte es del commit {str(reporte['evaluated_commit'])[:12]}, "
            f"no del {evaluado[:12]} "
            "que registra feature-meta.yaml"
        )
    if reporte["verdict"] != veredicto:
        raise RegistroError(
            f"feature-meta.yaml dice {veredicto} y el reporte dice {reporte['verdict']}"
        )
    if veredicto != "APPROVED":
        raise RegistroError(
            f"el Gate 2 emitió {veredicto} sobre el commit {evaluado[:12]}: "
            "corregí y empujá código "
            "para una nueva evaluación"
        )
    return f"{evaluado[:12]} (corrida {coincidente})"


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--feature", required=True)
    args = parser.parse_args()
    if find_spec(args.feature) is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    try:
        detalle = _verificar(args.feature)
    except RegistroError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"[gate2] {args.feature}: APPROVED sobre {detalle} verificado contra GitHub")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
