"""Registra el hash de `requirements.md` en feature-meta.yaml al aprobar el Gate 1.

Uso: python -m scripts.sfgf.record_freeze --feature FEAT-002
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

from .helpers import find_spec, load_yaml, write_yaml


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True)
    args = parser.parse_args()
    spec = find_spec(args.feature)
    if not spec:
        print(f"error: no existe la spec de {args.feature}", file=sys.stderr)
        return 2
    meta_path = spec / "feature-meta.yaml"
    meta = load_yaml(meta_path)
    meta.setdefault("lifecycle", {})["requirements_sha256"] = sha256(spec / "requirements.md")
    write_yaml(meta_path, meta)
    print(
        f"[freeze] hash registrado para {args.feature}: "
        f"{meta['lifecycle']['requirements_sha256'][:12]}…"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
