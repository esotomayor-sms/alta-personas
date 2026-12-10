"""Inyecta el archivo de progreso de la Feature actual al inicio de sesión (hook `SessionStart`).

Imprime el progreso a STDOUT (Kiro lo agrega al contexto) o nada si no aplica.
"""

from __future__ import annotations

from .helpers import feature_id_from_branch, find_spec, repo_root


def main() -> int:
    feature = feature_id_from_branch()
    if not feature:
        return 0
    spec = find_spec(feature)
    path = repo_root() / ".kiro" / "progress" / f"{feature}.md"
    if not path.is_file():
        print(f"Progreso de {feature}: todavía no existe (se crea al iniciar la construcción).")
        return 0
    print(path.read_text(encoding="utf-8"))
    print(
        f"\n> Nota: el progreso no es fuente de verdad. Verificá contra código, tests y la Spec "
        f"({spec})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
