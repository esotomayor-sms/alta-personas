"""Crea la carpeta de una Feature Spec desde las plantillas del proyecto."""

from __future__ import annotations

import argparse
from pathlib import Path

from .helpers import repo_root, write_yaml


def _crear_registro_de_findings(spec: Path, feature: str, slug: str) -> None:
    plantilla = repo_root() / ".kiro" / "spec-templates" / "implementation-findings.template.yaml"
    contenido = plantilla.read_text(encoding="utf-8")
    contenido = contenido.replace("FEAT-XXX", feature).replace("slug", slug)
    (spec / "implementation-findings.yaml").write_text(contenido, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--feature", required=True, help="Ej. FEAT-003")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--title", required=True)
    parser.add_argument("--wave", type=int, default=0)
    parser.add_argument("--domain", required=True, help="Ej. inventario")
    parser.add_argument("--t-shirt", choices=["XS", "S", "M", "L"], default="S")
    parser.add_argument("--dependencies", nargs="*", default=[])
    args = parser.parse_args()

    spec = repo_root() / ".kiro" / "specs" / f"{args.feature}-{args.slug}"
    spec.mkdir(parents=True, exist_ok=True)
    points = {"XS": 1, "S": 2, "M": 4, "L": 8}[args.t_shirt]
    meta = {
        "feature_id": args.feature,
        "slug": args.slug,
        "title": args.title,
        "product_wave": args.wave,
        "domain": args.domain,
        "dependencies": list(args.dependencies),
        "sizing": {
            "t_shirt": args.t_shirt,
            "spec_points": points,
            "workflow_variant": "requirements-first",
            "ears_clauses_count": 0,
            "pbt_properties_count": 0,
            "waves_count": 4,
        },
        "lifecycle": {
            "status": "DISCOVERY",
            "spec_version": "0.1.0",
            "ears_analysis_clean": False,
            "requirements_sha256": "",
            "gate_1_spec_signoff": {
                "client_approved": False,
                "client_approver": "",
                "client_approved_at": None,
                "architect_approved": False,
                "architect_approver": "",
                "architect_approved_at": None,
            },
            "gate_2_antigravity_validation": {
                "verdict": "PENDING",
                "attempts": 0,
                "last_evaluated_commit": "",
                "last_report_path": "",
            },
            "gate_3_client_uat": {
                "accepted": False,
                "accepted_at": None,
                "receipt_ref": "",
                "receipt_sha256": "",
                "merged_pr_url": "",
            },
            "gate_3_client_uat_history": [],
        },
        "telemetry": {
            "worktree_branch": f"feat/{args.feature}-{args.slug}",
            "started_building_at": None,
            "completed_validation_at": None,
            "released_at": None,
            "cycle_time_hours": None,
            "human_interventions_count": 0,
        },
    }
    write_yaml(spec / "feature-meta.yaml", meta)
    _crear_registro_de_findings(spec, args.feature, args.slug)
    for name in ("requirements.md", "design.md", "tasks.md"):
        (spec / name).write_text(
            f"# {name} — {args.feature}: {args.title}\n\n(Pendiente de redactar)\n",
            encoding="utf-8",
        )
    print(f"[spec] creada {spec.relative_to(repo_root())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
