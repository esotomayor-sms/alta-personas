"""Chequeo estático de los tests de una Feature contra su contrato (anti-gaming y trazabilidad).

Uso: python -m scripts.sfgf.lint_tests --feature FEAT-XXX

Hoy lo juzga solo un LLM, en el Gate 2. Esto lo hace de forma determinista, en segundos y en cada
commit; al LLM le queda lo que requiere juicio (un test tautológico).

Trazabilidad (`@pytest.mark.req("FEAT-XXX:REQ-YY.Z")` y `@pytest.mark.prop("FEAT-XXX:PROP-NN")`, en
una función, una clase o `pytestmark` de módulo):
- toda cláusula y toda propiedad del contrato tiene al menos un test marcado;
- toda marca de esta Feature apunta a un ID que existe.

Anti-gaming, dentro de las funciones `test_*` (los helpers no se juzgan):
- `assert … or True`, `assert True` y aserciones constantes;
- un `is not None` como ÚNICA aserción del test (con varias, el test al menos compara más de una
  cosa: lo juzga el LLM);
- `except Exception`, `except BaseException` o `except:` desnudo, y `suppress(Exception)`;
- `@settings(max_examples=<literal>)`, que anula el perfil (`dev`/`ci`/`gate`) de Hypothesis.
  Una expresión que lee el perfil (`min(settings.default.max_examples, 100)`) es legítima.

No se marca un test sin `assert`: puede verificar por dentro (`run_state_machine_as_test`).
Calibrado con 33 archivos de test del ciclo anterior: cero falsos positivos.
Salida: 0 = OK, 1 = errores, 2 = error de uso.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from .contrato import Contrato, cargar, padres
from .helpers import find_spec, repo_root

_IGNORADOS = {"__pycache__", ".venv", ".git", ".mypy_cache", ".ruff_cache", ".pytest_cache"}
_MARCA = re.compile(r"^(?:(?P<feature>[A-Z]+-\d+):)?(?P<id>(?:REQ|PROP)-[\w.-]+)$")


@dataclass
class Resultado:
    marcas: set[tuple[str, str]] = field(default_factory=set)  # (feature, id)
    errores: list[str] = field(default_factory=list)


def _archivos_de_test(raiz: Path) -> Iterator[Path]:
    carpeta = raiz / "tests"
    if not carpeta.is_dir():
        return
    for ruta in sorted(carpeta.rglob("*.py")):
        if not _IGNORADOS.intersection(ruta.relative_to(raiz).parts):
            yield ruta


def _marcas_de(nodo: ast.expr) -> list[str]:
    """IDs de `pytest.mark.req("...", "...")` / `pytest.mark.prop("...")` dentro de una expresión.

    Una marca puede llevar varios IDs, p. ej. `@pytest.mark.req("FEAT-000:REQ-03.1",
    "FEAT-000:REQ-03.2")`: el producto real las escribe así.
    """
    ids: list[str] = []
    for hijo in ast.walk(nodo):
        if (
            isinstance(hijo, ast.Call)
            and isinstance(hijo.func, ast.Attribute)
            and hijo.func.attr in {"req", "prop"}
            and isinstance(hijo.func.value, ast.Attribute)
            and hijo.func.value.attr == "mark"
        ):
            ids += [
                a.value
                for a in hijo.args
                if isinstance(a, ast.Constant) and isinstance(a.value, str)
            ]
    return ids


def _siempre_verdadero(expr: ast.expr) -> bool:
    if isinstance(expr, ast.Constant):
        return bool(expr.value)
    if isinstance(expr, ast.BoolOp) and isinstance(expr.op, ast.Or):
        return any(_siempre_verdadero(v) for v in expr.values)
    return False


def _es_assert_true_explicito(expr: ast.expr) -> bool:
    return isinstance(expr, ast.Constant) and expr.value is True


def _es_or_true(expr: ast.expr) -> bool:
    return (
        isinstance(expr, ast.BoolOp)
        and isinstance(expr.op, ast.Or)
        and any(isinstance(v, ast.Constant) and v.value is True for v in expr.values)
    )


def _is_not_none(expr: ast.expr) -> bool:
    return (
        isinstance(expr, ast.Compare)
        and len(expr.ops) == 1
        and isinstance(expr.ops[0], ast.IsNot)
        and isinstance(expr.comparators[0], ast.Constant)
        and expr.comparators[0].value is None
    )


def _atiende_la_excepcion(manejador: ast.ExceptHandler) -> bool:
    """¿El `except` hace algo con la falla? Relanzar, fallar el test o usar la excepción (guardarla
    para afirmarla después, como en un hilo) no es tragársela; `pass` sí."""
    for n in manejador.body:
        for hijo in ast.walk(n):
            if isinstance(hijo, ast.Raise):
                return True
            if isinstance(hijo, ast.Call) and ast.unparse(hijo.func).split(".")[-1] in {
                "fail",
                "skip",
                "xfail",
            }:
                return True
            if manejador.name and isinstance(hijo, ast.Name) and hijo.id == manejador.name:
                return True
    return False


def _es_suppress_de_todo(llamada: ast.Call) -> bool:
    nombre = ast.unparse(llamada.func)
    return nombre.split(".")[-1] == "suppress" and any(
        ast.unparse(a) in {"Exception", "BaseException"} for a in llamada.args
    )


def _anti_gaming(funcion: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    """Reglas que anulan un test, aplicadas al cuerpo de una función `test_*`."""
    problemas: list[str] = []
    asserts = [a for a in ast.walk(funcion) if isinstance(a, ast.Assert)]
    for a in asserts:
        if _es_or_true(a.test):
            problemas.append(f"línea {a.lineno}: `assert … or True` siempre pasa")
        elif _es_assert_true_explicito(a.test):
            problemas.append(f"línea {a.lineno}: `assert True` no verifica nada")
        elif _siempre_verdadero(a.test):
            problemas.append(f"línea {a.lineno}: aserción constante, siempre pasa")
    if len(asserts) == 1 and _is_not_none(asserts[0].test):
        problemas.append(
            f"línea {asserts[0].lineno}: la única aserción es `is not None`: no verifica el "
            "resultado"
        )
    for nodo in ast.walk(funcion):
        if isinstance(nodo, ast.ExceptHandler) and not _atiende_la_excepcion(nodo):
            if nodo.type is None:
                problemas.append(
                    f"línea {nodo.lineno}: except desnudo (`except:`) traga cualquier falla"
                )
            elif isinstance(nodo.type, ast.Name) and nodo.type.id in {"Exception", "BaseException"}:
                problemas.append(
                    f"línea {nodo.lineno}: `except {nodo.type.id}` traga cualquier falla"
                )
        elif isinstance(nodo, ast.Call) and _es_suppress_de_todo(nodo):
            problemas.append(f"línea {nodo.lineno}: `suppress(Exception)` traga cualquier falla")
    return problemas


def _max_examples_fijos(arbol: ast.AST) -> list[tuple[int, int]]:
    """`@settings(max_examples=<literal>)`: (línea, valor)."""
    fijos: list[tuple[int, int]] = []
    for n in ast.walk(arbol):
        if isinstance(n, ast.Call) and ast.unparse(n.func).split(".")[-1] == "settings":
            for k in n.keywords:
                if (
                    k.arg == "max_examples"
                    and isinstance(k.value, ast.Constant)
                    and isinstance(k.value.value, int)
                ):
                    fijos.append((n.lineno, k.value.value))
    return fijos


def _registrar_marcas(arbol: ast.Module, destino: set[tuple[str, str]]) -> None:
    """Marcas por función, por clase (se heredan a los métodos) y por `pytestmark` de módulo."""

    def anotar(textos: list[str]) -> None:
        for texto in textos:
            m = _MARCA.match(texto)
            if m:
                destino.add((m["feature"] or "", m["id"]))

    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            for decorador in nodo.decorator_list:
                anotar(_marcas_de(decorador))
        elif isinstance(nodo, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "pytestmark" for t in nodo.targets
        ):
            anotar(_marcas_de(nodo.value))


def revisar(contrato: Contrato, feature: str, raiz: Path) -> tuple[list[str], str]:
    """Errores de los tests de una Feature y un resumen."""
    resultado = Resultado()
    for ruta in _archivos_de_test(raiz):
        relativa = ruta.relative_to(raiz).as_posix()
        try:
            arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=relativa)
        except (SyntaxError, UnicodeDecodeError, OSError) as exc:
            resultado.errores.append(
                f"{relativa}: no se pudo analizar ({type(exc).__name__}): error de sintaxis o "
                "codificación; el resto de los chequeos no ve este archivo"
            )
            continue
        _registrar_marcas(arbol, resultado.marcas)
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.FunctionDef | ast.AsyncFunctionDef) and nodo.name.startswith(
                "test"
            ):
                resultado.errores += [f"{relativa}::{nodo.name}: {p}" for p in _anti_gaming(nodo)]
        resultado.errores += [
            f"{relativa}:{linea}: `max_examples={valor}` fijo anula el perfil de Hypothesis "
            "(dev/ci/gate); no fijar el número o leerlo del perfil (`min(settings.default…)`)"
            for linea, valor in _max_examples_fijos(arbol)
        ]

    del_feature = {i for f, i in resultado.marcas if f == feature}
    clausulas = [c.id for c in contrato.clausulas()]
    hijos = padres(clausulas)
    verificables = [c for c in clausulas if c not in hijos]
    propiedades = [p.id for p in contrato.propiedades()]
    conocidos = set(clausulas) | set(propiedades) | hijos

    resultado.errores += [
        f'{p} no tiene ningún test marcado con `@pytest.mark.prop("{feature}:{p}")`'
        for p in propiedades
        if p not in del_feature
    ]
    resultado.errores += [
        f'{c} no tiene ningún test marcado con `@pytest.mark.req("{feature}:{c}")`'
        for c in verificables
        if c not in del_feature
    ]
    resultado.errores += [
        f"hay una marca a {i}, que no existe en el contrato de {feature}"
        for i in sorted(del_feature - conocidos)
    ]
    resumen = f"{len(verificables)} cláusulas y {len(propiedades)} propiedades con test marcado"
    return resultado.errores, resumen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else None)
    parser.add_argument("--feature", required=True)
    args = parser.parse_args()
    spec = find_spec(args.feature)
    if spec is None:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    errores, resumen = revisar(cargar(spec), args.feature, repo_root())
    if errores:
        print(
            f"Errores en los tests de {args.feature}:\n- " + "\n- ".join(errores), file=sys.stderr
        )
        return 1
    print(f"[lint_tests] {args.feature}: {resumen}, sin errores.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
