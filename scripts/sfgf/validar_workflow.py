"""Valida en estático una receta de workflow de Kiro, sin lanzarla.

Uso:
    python -m scripts.sfgf.validar_workflow [--workflow RUTA] [--workspace DIR] [--modelos IDS]

Sustituye a `validate_workflow`, la herramienta que la documentación de Kiro pide correr antes de
lanzar una receta (https://kiro.dev/docs/workflows/authoring/). En Kiro IDE 1.4.86 y 1.7.2 esa
herramienta no está registrada: el IDE trae un validador interno que solo usa `run_workflow`, y
`run_workflow` lanza la receta si es válida. Hallado en el ciclo `crud-personas` (2026-12-10).

Errores (salida 1), según la lista documentada de `validate_workflow`:
- esquema: tipos de nodo, campos obligatorios y desconocidos, valores de `onMaxIterations`,
  `joinPolicy` y `completionSignal`;
- IDs de nodo duplicados; más de 50 pasos o más de 8 niveles de anidación;
- `stopWhen` mal formado, o `stopCondition` y `stopWhen` en el mismo `repeat`;
- `jsonPath` de `fileCheck` con `[`, `]`, `*`, `..` o un `$` después del primer segmento;
- referencias que no corren antes del paso que las usa: `{{previous.output}}` sin hermano anterior
  o dentro de una rama paralela, `{{id.output}}` y `{{artifacts.x}}` de un paso posterior, de otra
  rama paralela o del mismo paso;
- rutas literales de `fileCheck` fuera del workspace;
- un paso interactivo (`completion`) dentro de un `parallel`.

Avisos (no cambian la salida), según los avisos del validador interno del IDE:
- `{{nombre}}` sin declarar en `inputs` (Kiro lo deja como texto literal);
- un bucle cuyo archivo de parada no nombra ningún paso del bucle (puede no terminar);
- una ruta de `fileCheck` que depende de entradas (no se puede probar que quede en el workspace);
- un paso sin `modelId` (hereda el de la sesión que lanza la corrida);
- con `--modelos`, un `modelId` que no está en la lista (si no existe, el paso falla en su primera
  llamada al modelo);
- un agente que no es de los que trae Kiro (si es personalizado, Kiro lo verifica al crear la
  corrida).

No verifica lo que tampoco verifica `validate_workflow`: agentes personalizados, disponibilidad y
configuración de los `watch`, ni que los modelos existan de verdad.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

WORKFLOW_POR_DEFECTO = ".kiro/workflows/sf-gf-feature-delivery.workflow.yaml"
MAX_PASOS = 50
MAX_PROFUNDIDAD = 8

# Agentes de workflow que trae Kiro (docs de Kiro, "Author workflows"). `wf-workflow-creator` lo usa
# el orquestador, no una receta.
AGENTES_INCLUIDOS = frozenset(
    {
        "wf-planner",
        "wf-coder",
        "wf-design",
        "wf-design-reviewer",
        "wf-review-aggregator",
        "wf-pr-submitter",
        "wf-pr-responder",
        "wf-auto-researcher",
        "semantic_reviewer",
    }
)
CLAVES_RAIZ = frozenset({"name", "description", "inputs", "modelId", "effortLevel", "steps"})
# tipo de nodo → (campos obligatorios, campos opcionales)
CLAVES_NODO: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "step": (
        frozenset({"type", "id", "agent", "prompt"}),
        frozenset({"artifacts", "captureOutput", "completion", "modelId", "effortLevel"}),
    ),
    "sequence": (frozenset({"type", "id", "steps"}), frozenset()),
    "repeat": (
        frozenset({"type", "id", "steps", "maxIterations", "onMaxIterations"}),
        frozenset({"stopCondition", "stopWhen"}),
    ),
    "parallel": (frozenset({"type", "id", "branches", "joinPolicy"}), frozenset()),
    "watch": (frozenset({"type", "id", "handler", "config"}), frozenset({"idleTimeoutSec"})),
}
ON_MAX_ITERATIONS = frozenset({"abort", "continue", "pause"})
JOIN_POLICY = frozenset({"all", "allSettled", "any"})
COMPLETION_SIGNAL = frozenset({"success", "need_input", "error"})
CAMPOS_STOP = frozenset({"containsText", "completionSignal", "fileCheck"})
HANDLERS = frozenset({"github-pr", "command"})

_PLANTILLA = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
_STOP_WHEN_TERMINAL = re.compile(r"\s*([\w-]+)\.terminal\s*")
_STOP_WHEN_CONTAINS = re.compile(r"\s*\{\{[^{}]+\}\}\s+contains\s+\S.*")


@dataclass
class Resultado:
    errores: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


@dataclass
class _Nodo:
    datos: dict[str, Any]
    # Una entrada por nivel desde la raíz: (tipo del contenedor, índice dentro de él).
    ruta: tuple[tuple[str, int], ...]
    hermanos: list[Any]

    @property
    def id(self) -> str:
        return str(self.datos.get("id", "?"))

    @property
    def tipo(self) -> Any:
        return self.datos.get("type")

    @property
    def en_paralelo(self) -> bool:
        return self.ruta[-1][0] == "parallel"

    @property
    def indice(self) -> int:
        return self.ruta[-1][1]


def _recorrer(
    nodos: Any, contenedor: str, ruta: tuple[tuple[str, int], ...], r: Resultado
) -> list[_Nodo]:
    if not isinstance(nodos, list):
        r.errores.append(f"se esperaba una lista de nodos en {_donde(ruta)}")
        return []
    salida: list[_Nodo] = []
    for i, datos in enumerate(nodos):
        if not isinstance(datos, dict):
            r.errores.append(f"el nodo {i} de {_donde(ruta)} no es un objeto")
            continue
        nodo = _Nodo(datos, (*ruta, (contenedor, i)), nodos)
        salida.append(nodo)
        if datos.get("type") in ("sequence", "repeat"):
            salida += _recorrer(datos.get("steps", []), "sequence", nodo.ruta, r)
        elif datos.get("type") == "parallel":
            salida += _recorrer(datos.get("branches", []), "parallel", nodo.ruta, r)
    return salida


def _donde(ruta: tuple[tuple[str, int], ...]) -> str:
    return "la raíz" if not ruta else "/".join(str(i) for _, i in ruta)


def _corre_antes(a: _Nodo, b: _Nodo) -> bool:
    """`a` termina antes de que empiece `b`: hermanos anteriores de una secuencia."""
    for (contenedor, ia), (_, ib) in zip(a.ruta, b.ruta, strict=False):
        if ia != ib:
            return contenedor != "parallel" and ia < ib
    return False  # mismo nodo, o uno contiene al otro


def _textos(nodo: _Nodo) -> list[str]:
    artefactos = nodo.datos.get("artifacts") or {}
    valores = artefactos.values() if isinstance(artefactos, dict) else []
    return [str(nodo.datos.get("prompt", "")), *(str(v) for v in valores)]


def _validar_estructura(nodos: list[_Nodo], r: Resultado) -> dict[str, _Nodo]:
    por_id: dict[str, _Nodo] = {}
    for n in nodos:
        d = n.datos
        if n.tipo not in CLAVES_NODO:
            r.errores.append(f"{n.id}: type inválido {n.tipo!r}")
            continue
        obligatorios, opcionales = CLAVES_NODO[n.tipo]
        for falta in sorted(obligatorios - set(d)):
            r.errores.append(f"{n.id}: falta el campo obligatorio {falta!r}")
        for extra in sorted(set(d) - obligatorios - opcionales):
            r.errores.append(f"{n.id}: campo desconocido {extra!r}")
        if n.id in por_id:
            r.errores.append(f"id duplicado: {n.id!r}")
        por_id.setdefault(n.id, n)

        if n.tipo == "step":
            if not str(d.get("prompt", "")).strip():
                r.errores.append(f"{n.id}: prompt vacío")
            if "artifacts" in d and not isinstance(d["artifacts"], dict):
                r.errores.append(f"{n.id}: artifacts debe ser un mapa nombre: ruta")
            if "captureOutput" in d and not isinstance(d["captureOutput"], bool):
                r.errores.append(f"{n.id}: captureOutput debe ser true o false")
            if "completion" in d and any(c == "parallel" for c, _ in n.ruta):
                r.errores.append(
                    f"{n.id}: un paso interactivo (completion) no puede ir en parallel"
                )
            agente = d.get("agent")
            if agente not in AGENTES_INCLUIDOS:
                r.avisos.append(
                    f"{n.id}: el agente {agente!r} no es de los que trae Kiro; si es "
                    "personalizado, Kiro lo verifica recién al crear la corrida"
                )
        elif n.tipo == "repeat":
            maximo = d.get("maxIterations")
            if not isinstance(maximo, int) or isinstance(maximo, bool) or maximo < 1:
                r.errores.append(f"{n.id}: maxIterations debe ser un entero positivo")
            if d.get("onMaxIterations") not in ON_MAX_ITERATIONS:
                r.errores.append(f"{n.id}: onMaxIterations inválido {d.get('onMaxIterations')!r}")
            if "stopCondition" in d and "stopWhen" in d:
                r.errores.append(f"{n.id}: stopCondition y stopWhen en el mismo repeat")
        elif n.tipo == "parallel":
            if d.get("joinPolicy") not in JOIN_POLICY:
                r.errores.append(f"{n.id}: joinPolicy inválido {d.get('joinPolicy')!r}")
        elif n.tipo == "watch":
            _validar_watch(n, r)

    pasos = sum(1 for n in nodos if n.tipo == "step")
    if pasos > MAX_PASOS:
        r.errores.append(f"{pasos} pasos: el máximo es {MAX_PASOS}")
    profundidad = max((len(n.ruta) for n in nodos), default=0)
    if profundidad > MAX_PROFUNDIDAD:
        r.errores.append(f"{profundidad} niveles de anidación: el máximo es {MAX_PROFUNDIDAD}")
    return por_id


def _validar_watch(n: _Nodo, r: Resultado) -> None:
    handler = n.datos.get("handler")
    config = n.datos.get("config")
    if handler not in HANDLERS:
        r.avisos.append(f"{n.id}: handler {handler!r} no es de los que trae Kiro")
    if not isinstance(config, dict):
        r.errores.append(f"{n.id}: config debe ser un objeto")
        return
    if handler == "command":
        comando = config.get("command")
        if not isinstance(comando, str) or not comando.strip():
            r.errores.append(f"{n.id}: el handler command necesita config.command")
        elif _PLANTILLA.search(comando):
            r.errores.append(f"{n.id}: config.command no admite plantillas {{{{...}}}}")
        if "args" in config:
            r.errores.append(f"{n.id}: config.args no existe; los argumentos van en command")
    if handler == "github-pr" and not ({"prRef", "url"} & set(config)):
        r.errores.append(f"{n.id}: el handler github-pr necesita config.prRef o config.url")


def _validar_paradas(
    nodos: list[_Nodo], por_id: dict[str, _Nodo], workspace: Path, r: Resultado
) -> None:
    for n in nodos:
        for campo in ("stopCondition", "completion"):
            if campo in n.datos:
                _validar_condicion(n, campo, n.datos[campo], nodos, workspace, r)
        stop_when = n.datos.get("stopWhen")
        if stop_when is None:
            continue
        terminal = _STOP_WHEN_TERMINAL.fullmatch(str(stop_when))
        if terminal:
            watch = por_id.get(terminal.group(1))
            if watch is None or watch.tipo != "watch":
                r.errores.append(f"{n.id}: stopWhen nombra un watch que no existe")
        elif not _STOP_WHEN_CONTAINS.fullmatch(str(stop_when)):
            r.errores.append(f"{n.id}: stopWhen mal formado: {stop_when!r}")


def _validar_condicion(
    n: _Nodo, campo: str, cond: Any, nodos: list[_Nodo], workspace: Path, r: Resultado
) -> None:
    if not isinstance(cond, dict) or not cond or not set(cond) <= CAMPOS_STOP:
        r.errores.append(f"{n.id}: {campo} debe tener solo {sorted(CAMPOS_STOP)}")
        return
    if "completionSignal" in cond and cond["completionSignal"] not in COMPLETION_SIGNAL:
        r.errores.append(f"{n.id}: completionSignal inválido {cond['completionSignal']!r}")
    file_check = cond.get("fileCheck")
    if file_check is None:
        return
    if not isinstance(file_check, dict) or not {"path", "jsonPath", "value"} <= set(file_check):
        r.errores.append(f"{n.id}: fileCheck necesita path, jsonPath y value")
        return

    json_path = str(file_check["jsonPath"])
    malos = [t for t in ("[", "]", "*", "..") if t in json_path]
    if "$" in json_path.split(".")[1:]:
        malos.append("$ después del primer segmento")
    if malos:
        r.errores.append(f"{n.id}: jsonPath {json_path!r} usa {', '.join(malos)}")

    ruta = str(file_check["path"])
    if _PLANTILLA.search(ruta):
        r.avisos.append(
            f"{n.id}: fileCheck.path {ruta!r} depende de entradas; queda dentro del workspace "
            "solo si la raíz abierta en Kiro la contiene"
        )
    else:
        absoluta = Path(ruta) if Path(ruta).is_absolute() else workspace / ruta
        raiz = workspace.resolve()
        if raiz != absoluta.resolve() and raiz not in absoluta.resolve().parents:
            r.errores.append(f"{n.id}: fileCheck.path fuera del workspace: {ruta}")

    if campo == "stopCondition":
        dentro = [m for m in nodos if m.tipo == "step" and m.ruta[: len(n.ruta)] == n.ruta]
        if not any(ruta in texto for m in dentro for texto in _textos(m)):
            r.avisos.append(
                f"{n.id}: ningún paso del bucle nombra {ruta!r} en su prompt o sus artefactos; "
                "el bucle puede no terminar nunca"
            )


def _validar_plantillas(
    nodos: list[_Nodo], por_id: dict[str, _Nodo], entradas: set[str], r: Resultado
) -> None:
    con_salida = {
        n.id
        for n in nodos
        if n.tipo == "watch" or (n.tipo == "step" and n.datos.get("captureOutput", True))
    }
    declarantes: dict[str, list[_Nodo]] = {}
    for n in nodos:
        artefactos = n.datos.get("artifacts") if n.tipo == "step" else None
        for nombre in artefactos if isinstance(artefactos, dict) else {}:
            declarantes.setdefault(str(nombre), []).append(n)

    sin_declarar: set[str] = set()
    for n in nodos:
        if n.tipo != "step":
            continue
        for texto in _textos(n):
            for ref in _PLANTILLA.findall(texto):
                error = _referencia_invalida(n, ref, por_id, con_salida, declarantes)
                if error:
                    r.errores.append(f"{n.id}: {{{{{ref}}}}} {error}")
                elif "." not in ref and ref not in entradas:
                    sin_declarar.add(ref)
    for n in nodos:
        for campo in ("stopCondition", "completion"):
            cond = n.datos.get(campo)
            file_check = cond.get("fileCheck") if isinstance(cond, dict) else None
            ruta = file_check.get("path", "") if isinstance(file_check, dict) else ""
            sin_declarar |= {
                ref for ref in _PLANTILLA.findall(str(ruta)) if "." not in ref
            } - entradas
    for ref in sorted(sin_declarar):
        r.avisos.append(f"{{{{{ref}}}}} no está declarada en inputs: Kiro la deja como texto")


def _referencia_invalida(
    n: _Nodo,
    ref: str,
    por_id: dict[str, _Nodo],
    con_salida: set[str],
    declarantes: dict[str, list[_Nodo]],
) -> str | None:
    partes = ref.split(".")
    if ref == "previous.output":
        if n.en_paralelo:
            return "dentro de una rama paralela, que no tiene un hermano anterior garantizado"
        anteriores = n.hermanos[: n.indice]
        if not any(isinstance(h, dict) and h.get("id") in con_salida for h in anteriores):
            return "sin un hermano anterior que capture salida"
        return None
    if partes[0] == "artifacts" and len(partes) == 2:
        quienes = declarantes.get(partes[1])
        if not quienes:
            return f"pero ningún paso declara el artefacto {partes[1]!r}"
        if not any(_corre_antes(p, n) for p in quienes):
            nombres = ", ".join(p.id for p in quienes)
            return f"pero ningún paso que lo declara ({nombres}) corre antes"
        return None
    es_salida = partes[-1] == "output" and (
        len(partes) == 2 or (len(partes) == 3 and partes[0] == "steps")
    )
    if es_salida:
        origen = por_id.get(partes[-2])
        if origen is None:
            return f"pero no existe un nodo {partes[-2]!r}"
        if origen.id not in con_salida:
            return f"pero {origen.id!r} no captura salida"
        if not _corre_antes(origen, n):
            return f"pero {origen.id!r} no corre antes"
    return None


def _validar_modelos(
    workflow: dict[str, Any], nodos: list[_Nodo], modelos: set[str], r: Resultado
) -> None:
    por_defecto = workflow.get("modelId")
    for n in nodos:
        if n.tipo != "step":
            continue
        modelo = n.datos.get("modelId")
        if modelo in (None, "auto"):
            if por_defecto in (None, "auto"):
                r.avisos.append(
                    f"{n.id} ({n.datos.get('agent')}): no fija modelId; hereda el de la sesión "
                    "que lanza la corrida"
                )
            continue
        if modelos and str(modelo) not in modelos:
            r.avisos.append(
                f"{n.id}: modelId {modelo!r} no está en --modelos; si no existe, el paso falla "
                "en su primera llamada al modelo"
            )
    if modelos and por_defecto not in (None, "auto") and str(por_defecto) not in modelos:
        r.avisos.append(f"modelId de la receta {por_defecto!r} no está en --modelos")


def _nodo(por_id: dict[str, _Nodo], ident: str, tipo: str, r: Resultado) -> _Nodo | None:
    nodo = por_id.get(ident)
    if nodo is None or nodo.tipo != tipo:
        r.errores.append(f"sf-gf-feature-delivery: falta {tipo} {ident!r}")
        return None
    return nodo


def _validar_receta_delivery(por_id: dict[str, _Nodo], r: Resultado) -> None:
    """Controles semánticos que solo puede exigir la receta SF-GF versionada."""
    bucles = {
        "design-consistency-loop": (1, "design-review.json"),
        "tdd-implementation-and-review-loop": (3, "internal-code-review.json"),
    }
    for ident, (maximo, artefacto) in bucles.items():
        bucle = _nodo(por_id, ident, "repeat", r)
        if bucle is None:
            continue
        if bucle.datos.get("maxIterations") != maximo or bucle.datos.get("onMaxIterations") != "pause":
            r.errores.append(
                f"{ident}: debe conservar maxIterations {maximo} y onMaxIterations: pause"
            )
        file_check = (bucle.datos.get("stopCondition") or {}).get("fileCheck")
        if not isinstance(file_check, dict) or not str(file_check.get("path", "")).endswith(artefacto):
            r.errores.append(f"{ident}: debe detenerse solo con el fileCheck de {artefacto}")

    setup = _nodo(por_id, "setup-worktree", "step", r)
    if setup is not None and "archive_workflow_artifacts --feature {{feature_id}} --phase setup" not in str(
        setup.datos.get("prompt", "")
    ):
        r.errores.append("setup-worktree: debe archivar evidencia anterior con el helper versionado")

    tdd = _nodo(por_id, "tdd-implementation-and-review-loop", "repeat", r)
    archive = _nodo(por_id, "archive-before-internal-review", "step", r)
    revisiones = _nodo(por_id, "dual-model-internal-reviews", "parallel", r)
    agregador = _nodo(por_id, "aggregate-internal-reviews", "step", r)
    if archive is not None and (
        "archive_workflow_artifacts --feature {{feature_id}} --phase before-review"
        not in str(archive.datos.get("prompt", ""))
    ):
        r.errores.append("archive-before-internal-review: debe usar el helper antes de revisar")
    if tdd is not None and archive is not None and revisiones is not None and agregador is not None:
        directos = [
            nodo
            for nodo in por_id.values()
            if len(nodo.ruta) == len(tdd.ruta) + 1 and nodo.ruta[:-1] == tdd.ruta
        ]
        orden = {nodo.id: nodo.indice for nodo in directos}
        esperados = [
            "execute-tdd-waves",
            "archive-before-internal-review",
            "dual-model-internal-reviews",
            "aggregate-internal-reviews",
        ]
        if any(ident not in orden for ident in esperados) or [orden[ident] for ident in esperados] != sorted(
            orden[ident] for ident in esperados
        ):
            r.errores.append("tdd-implementation-and-review-loop: el archivo debe preceder a ambas revisiones y al agregador")

    if revisiones is not None:
        if revisiones.datos.get("joinPolicy") != "all":
            r.errores.append("dual-model-internal-reviews: joinPolicy debe ser all")
        for ident, nombre in (
            ("review-logic-and-tdd", "review_a"),
            ("review-arch-and-security", "review_b"),
        ):
            revisor = _nodo(por_id, ident, "step", r)
            ruta = (revisor.datos.get("artifacts") or {}).get(nombre) if revisor else None
            if ruta != f"{{{{worktree_path}}}}/.kiro/workflow-runs/{{{{feature_id}}}}-review-{'a' if nombre == 'review_a' else 'b'}.md":
                r.errores.append(f"{ident}: debe escribir su informe en la ruta canónica actual")
            if revisor is not None:
                prompt = str(revisor.datos.get("prompt", ""))
                if "volvé a leer" not in prompt:
                    r.errores.append(f"{ident}: debe releer su informe antes de informar éxito")
                if "validar_informe_revision" not in prompt:
                    r.errores.append(f"{ident}: debe validar su informe manual antes de informar éxito")

    if agregador is not None:
        prompt = str(agregador.datos.get("prompt", ""))
        if (
            "{{artifacts.review_a}}" not in prompt
            or "{{artifacts.review_b}}" not in prompt
            or "REVISE" not in prompt
            or "validar_informe_revision" not in prompt
        ):
            r.errores.append(
                "aggregate-internal-reviews: debe validar ambos informes y fallar REVISE si faltan"
            )
        ruta = (agregador.datos.get("artifacts") or {}).get("internal_review")
        if ruta != "{{worktree_path}}/{{spec_dir}}/internal-code-review.json":
            r.errores.append("aggregate-internal-reviews: debe escribir el informe interno canónico")

    if tdd is not None:
        file_check = (tdd.datos.get("stopCondition") or {}).get("fileCheck")
        esperado = {
            "path": "{{worktree_path}}/{{spec_dir}}/internal-code-review.json",
            "jsonPath": "$.verdict",
            "value": "APPROVED",
        }
        if file_check != esperado:
            r.errores.append("tdd-implementation-and-review-loop: APPROVED solo habilita el handoff desde internal-code-review.json")


def validar(
    workflow: Any, workspace: Path, modelos: set[str] | frozenset[str] = frozenset()
) -> Resultado:
    """Errores y avisos de la receta, en el orden en que aparecen."""
    r = Resultado()
    if not isinstance(workflow, dict):
        r.errores.append("la receta no es un objeto")
        return r
    for clave in sorted(set(workflow) - CLAVES_RAIZ):
        r.errores.append(f"clave desconocida en la raíz: {clave!r}")
    if not isinstance(workflow.get("name"), str) or not workflow["name"].strip():
        r.errores.append("falta name")
    if "steps" not in workflow:
        r.errores.append("falta steps")
    inputs = workflow.get("inputs") or {}
    if not isinstance(inputs, dict):
        r.errores.append("inputs debe ser un mapa nombre: tipo")
        inputs = {}

    nodos = _recorrer(workflow.get("steps", []), "sequence", (), r)
    por_id = _validar_estructura(nodos, r)
    _validar_paradas(nodos, por_id, workspace, r)
    _validar_plantillas(nodos, por_id, {str(k) for k in inputs}, r)
    _validar_modelos(workflow, nodos, set(modelos), r)
    if workflow.get("name") == "sf-gf-feature-delivery":
        _validar_receta_delivery(por_id, r)
    return r


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else None)
    parser.add_argument("--workflow", type=Path, default=Path(WORKFLOW_POR_DEFECTO))
    parser.add_argument(
        "--workspace",
        type=Path,
        default=Path.cwd(),
        help="raíz que va a estar abierta en Kiro al lanzar la receta (por defecto, la actual)",
    )
    parser.add_argument(
        "--modelos",
        default="",
        help="IDs de modelo que sirve Kiro, separados por comas; avisa por los que no estén",
    )
    args = parser.parse_args()
    if not args.workflow.is_file():
        print(f"error: no existe el workflow {args.workflow}", file=sys.stderr)
        return 2
    try:
        workflow = yaml.safe_load(args.workflow.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        print(f"error: {args.workflow} no se puede leer como YAML: {exc}", file=sys.stderr)
        return 2
    modelos = {m.strip() for m in args.modelos.split(",") if m.strip()}
    r = validar(workflow, args.workspace, modelos)

    for aviso in r.avisos:
        print(f"AVISO  {aviso}")
    for error in r.errores:
        print(f"ERROR  {error}", file=sys.stderr)
    print(f"[workflow] {args.workflow}: {len(r.errores)} errores, {len(r.avisos)} avisos.")
    return 1 if r.errores else 0


if __name__ == "__main__":
    raise SystemExit(main())
