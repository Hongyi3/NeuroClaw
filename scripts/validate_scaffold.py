#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import re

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
    "milestones/README.md",
    "milestones/CURRENT_MILESTONE.md",
    "milestones/templates/MILESTONE_TEMPLATE.md",
    "milestones/M01-foundation-and-governance.md",
    "milestones/M02-standards-and-archive-layer.md",
    "milestones/M03-flagship-pipelines-and-benchmarks.md",
    "milestones/M04-release-citation-and-paper.md",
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

REQUIRED_CURRENT_MILESTONE_SECTIONS = [
    "## Current Milestone ID and Title",
    "## Active Milestone File",
    "## Current Stage",
    "## Current Status",
    "## Date Last Updated",
    "## Issues Completed",
    "## Issue Currently in Progress",
    "## Next Unresolved Issue",
    "## Blockers",
    "## Milestone Exit Checklist",
    "## Next Milestone After Current",
]

REQUIRED_MILESTONE_SECTIONS = [
    "## Objective",
    "## Why This Milestone Matters Scientifically and Strategically",
    "## In-Scope Issues",
    "## Out-of-Scope Work",
    "## Entry Criteria",
    "## Exit Criteria",
    "## Required Validation Commands",
    "## Required Artifacts",
    "## Risks and Blockers",
    "## Progress Log",
    "## Current Status",
    "## Next Unresolved Issue",
    "## Milestone-Specific Quality Gates",
]

MILESTONE_PATHS = [
    ROOT / "milestones" / "M01-foundation-and-governance.md",
    ROOT / "milestones" / "M02-standards-and-archive-layer.md",
    ROOT / "milestones" / "M03-flagship-pipelines-and-benchmarks.md",
    ROOT / "milestones" / "M04-release-citation-and-paper.md",
]

CURRENT_MILESTONE_PATH = ROOT / "milestones" / "CURRENT_MILESTONE.md"
MILESTONE_TEMPLATE_PATH = ROOT / "milestones" / "templates" / "MILESTONE_TEMPLATE.md"
ALLOWED_CURRENT_STAGES = {"Ready", "In Progress", "Validation", "Blocked", "Complete"}
FINAL_MILESTONE_ID = "M04"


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


def validate_required_sections(path: Path, required_sections: list[str]) -> str:
    text = path.read_text(encoding="utf-8")
    for section in required_sections:
        if section not in text:
            raise AssertionError(f"{path} is missing required section: {section}")
    return text


def extract_section(text: str, heading: str) -> str:
    pattern = rf"^{re.escape(heading)}\n(?P<body>.*?)(?=^## |\Z)"
    match = re.search(pattern, text, flags=re.MULTILINE | re.DOTALL)
    if not match:
        raise AssertionError(f"Unable to extract section {heading!r}")
    return match.group("body").strip()


def strip_inline_markup(value: str) -> str:
    value = value.strip()
    if value.startswith("- "):
        value = value[2:].strip()
    if value.startswith("`") and value.endswith("`"):
        value = value[1:-1].strip()
    return value


def first_nonempty_line(section_body: str) -> str:
    for line in section_body.splitlines():
        stripped = strip_inline_markup(line)
        if stripped:
            return stripped
    raise AssertionError("Expected a non-empty section body")


def extract_labeled_value(section_body: str, label: str) -> str:
    for line in section_body.splitlines():
        stripped = line.strip()
        if stripped.startswith(f"{label}:"):
            return strip_inline_markup(stripped.split(":", 1)[1])
    raise AssertionError(f"Expected {label}: entry in section body")


def extract_milestone_id(value: str) -> str:
    match = re.match(r"(M\d{2})\b", value)
    if not match:
        raise AssertionError(f"Invalid milestone identifier: {value}")
    return match.group(1)


def validate_milestones() -> None:
    current_text = validate_required_sections(
        CURRENT_MILESTONE_PATH, REQUIRED_CURRENT_MILESTONE_SECTIONS
    )
    validate_required_sections(MILESTONE_TEMPLATE_PATH, REQUIRED_MILESTONE_SECTIONS)

    for milestone_path in MILESTONE_PATHS:
        validate_required_sections(milestone_path, REQUIRED_MILESTONE_SECTIONS)

    current_stage = first_nonempty_line(
        extract_section(current_text, "## Current Stage")
    )
    if current_stage not in ALLOWED_CURRENT_STAGES:
        raise AssertionError(
            "milestones/CURRENT_MILESTONE.md has an invalid current stage: "
            f"{current_stage}"
        )

    current_milestone_value = first_nonempty_line(
        extract_section(current_text, "## Current Milestone ID and Title")
    )
    current_milestone_id = extract_milestone_id(current_milestone_value)

    active_milestone_rel = first_nonempty_line(
        extract_section(current_text, "## Active Milestone File")
    )
    active_milestone_path = ROOT / active_milestone_rel
    if not active_milestone_path.exists():
        raise AssertionError(
            "Referenced active milestone file does not exist: "
            f"{active_milestone_rel}"
        )

    current_next_issue = first_nonempty_line(
        extract_section(current_text, "## Next Unresolved Issue")
    )
    active_text = active_milestone_path.read_text(encoding="utf-8")
    active_next_issue = first_nonempty_line(
        extract_section(active_text, "## Next Unresolved Issue")
    )
    if current_next_issue != active_next_issue:
        raise AssertionError(
            "Next unresolved issue mismatch between CURRENT_MILESTONE.md and "
            f"{active_milestone_rel}: {current_next_issue!r} != {active_next_issue!r}"
        )

    if current_milestone_id == FINAL_MILESTONE_ID:
        return

    next_milestone_section = extract_section(
        current_text, "## Next Milestone After Current"
    )
    next_milestone_rel = extract_labeled_value(next_milestone_section, "File")
    next_milestone_path = ROOT / next_milestone_rel
    if not next_milestone_path.exists():
        raise AssertionError(
            "Referenced next milestone file does not exist: "
            f"{next_milestone_rel}"
        )


def main() -> int:
    for rel_path in REQUIRED_TOP_LEVEL:
        assert_exists(rel_path)
    validate_catalog()
    validate_skill_docs()
    validate_milestones()
    print("Scaffold validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
