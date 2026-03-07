#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REPORT_DIRECTORIES = (
    "figures",
    "tables",
    "reproducibility",
    "provenance",
)

TEXT_PLACEHOLDERS = {
    "report.md": "# ClawNeuro Report\n",
    "reproducibility/commands.sh": (
        "#!/usr/bin/env bash\n"
        "# Record the exact commands used for this run.\n"
    ),
    "reproducibility/environment.yml": (
        "# Record the exact runtime environment for this run.\n"
    ),
    "reproducibility/checksums.sha256": (
        "# Record sha256 checksums for generated artifacts.\n"
    ),
    "reproducibility/analysis_log.md": (
        "# Analysis Log\n\n"
        "Scaffold created. Populate this log with timestamps, decisions, and tool output.\n"
    ),
}

JSON_PLACEHOLDERS = {
    "result.json": {},
    "qc.json": {},
    "provenance/dataset_manifest.json": {"datasets": []},
    "provenance/ro-crate-metadata.json": {},
}


def _write_text_if_missing(path: Path, contents: str) -> None:
    if path.exists():
        return
    path.write_text(contents, encoding="utf-8")


def _write_json_if_missing(path: Path, contents: Any) -> None:
    if path.exists():
        return
    path.write_text(json.dumps(contents, indent=2) + "\n", encoding="utf-8")


def initialize_report_bundle(output_dir: Any, *, include_nidm: bool = False) -> Path:
    """Create the canonical ClawNeuro report bundle without overwriting existing files."""

    report_root = Path(output_dir)
    report_root.mkdir(parents=True, exist_ok=True)

    for relative_dir in REPORT_DIRECTORIES:
        (report_root / relative_dir).mkdir(parents=True, exist_ok=True)

    if include_nidm:
        (report_root / "provenance" / "nidm").mkdir(parents=True, exist_ok=True)

    for relative_path, contents in TEXT_PLACEHOLDERS.items():
        _write_text_if_missing(report_root / relative_path, contents)

    for relative_path, contents in JSON_PLACEHOLDERS.items():
        _write_json_if_missing(report_root / relative_path, contents)

    return report_root

