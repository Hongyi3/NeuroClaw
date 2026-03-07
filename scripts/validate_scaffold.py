#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]

REQUIRED_TOP_LEVEL = [
    "README.md",
    "START_HERE.md",
    "AGENTS.md",
    "CONTRIBUTING.md",
    "GOVERNANCE.md",
    "docs/architecture.md",
    "docs/output-contract.md",
    "docs/standards-charter.md",
    "docs/benchmark-suite.md",
    "benchmarks/manifest.yaml",
    "skills/catalog.json",
]

REQUIRED_SKILL_SECTIONS = [
    "## Why This Exists",
    "## Core Capabilities",
    "## Input Formats",
    "## Workflow",
    "## CLI Reference",
    "## Demo",
    "## Output Structure",
    "## Dependencies",
    "## Safety",
    "## Integration with Neuro Orchestrator",
]


def assert_exists(rel_path: str) -> None:
    path = ROOT / rel_path
    if not path.exists():
        raise AssertionError(f"Missing required file: {rel_path}")


def validate_catalog() -> None:
    catalog_path = ROOT / "skills" / "catalog.json"
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    if "skills" not in data or not data["skills"]:
        raise AssertionError("skills/catalog.json must contain at least one skill entry")


def validate_skill_docs() -> None:
    skills_dir = ROOT / "skills"
    for skill_dir in sorted(skills_dir.iterdir()):
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue
        text = skill_md.read_text(encoding="utf-8")
        for section in REQUIRED_SKILL_SECTIONS:
            if section not in text:
                raise AssertionError(f"{skill_md} is missing required section: {section}")


def main() -> int:
    for rel_path in REQUIRED_TOP_LEVEL:
        assert_exists(rel_path)
    validate_catalog()
    validate_skill_docs()
    print("Scaffold validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
