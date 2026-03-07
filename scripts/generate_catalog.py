#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
CATALOG_PATH = SKILLS_DIR / "catalog.json"


def extract_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path} is missing YAML frontmatter")
    try:
        _, raw, _ = text.split("---\n", 2)
    except ValueError as exc:
        raise ValueError(f"{path} has malformed YAML frontmatter") from exc
    data = yaml.safe_load(raw) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} frontmatter must parse to a dictionary")
    return data


def build_catalog() -> dict:
    skills = []
    for skill_dir in sorted(SKILLS_DIR.iterdir()):
        if not skill_dir.is_dir():
            continue
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        meta = extract_frontmatter(skill_md)
        entry = {
            "name": meta["name"],
            "description": meta["description"],
            "version": meta.get("version", "0.1.0"),
            "license": meta.get("license", "MIT"),
            "status": meta.get("status", "scaffolded"),
            "priority": meta.get("priority", "backlog"),
            "tags": meta.get("tags", []),
            "trigger_keywords": (
                meta.get("metadata", {})
                .get("openclaw", {})
                .get("trigger_keywords", [])
            ),
            "path": f"skills/{skill_dir.name}/SKILL.md",
        }
        skills.append(entry)
    catalog = {
        "project": "ClawNeuro",
        "schema_version": "0.1.0",
        "generated_from": "scripts/generate_catalog.py",
        "skills": skills,
    }
    return catalog


def main() -> int:
    catalog = build_catalog()
    CATALOG_PATH.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {CATALOG_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
