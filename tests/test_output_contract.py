from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from output_contract import initialize_report_bundle

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_BUNDLE_PATHS = {
    "figures",
    "provenance",
    "provenance/dataset_manifest.json",
    "provenance/ro-crate-metadata.json",
    "qc.json",
    "report.md",
    "reproducibility",
    "reproducibility/analysis_log.md",
    "reproducibility/checksums.sha256",
    "reproducibility/commands.sh",
    "reproducibility/environment.yml",
    "result.json",
    "tables",
}


def bundle_paths(report_root: Path) -> set[str]:
    return {
        path.relative_to(report_root).as_posix()
        for path in report_root.rglob("*")
    }


def test_initialize_report_bundle_creates_expected_tree(tmp_path: Path) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    assert report_root == tmp_path / "report"
    assert bundle_paths(report_root) == EXPECTED_BUNDLE_PATHS


def test_initialize_report_bundle_preserves_existing_files(tmp_path: Path) -> None:
    report_root = tmp_path / "report"
    report_root.mkdir(parents=True)
    (report_root / "result.json").write_text('{"status": "preserved"}\n', encoding="utf-8")
    (report_root / "report.md").write_text("# Existing Report\n", encoding="utf-8")

    initialize_report_bundle(report_root)

    assert (report_root / "result.json").read_text(encoding="utf-8") == '{"status": "preserved"}\n'
    assert (report_root / "report.md").read_text(encoding="utf-8") == "# Existing Report\n"
    assert bundle_paths(report_root) == EXPECTED_BUNDLE_PATHS


def test_initialize_report_bundle_omits_optional_nidm_by_default(tmp_path: Path) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    assert not (report_root / "provenance" / "nidm").exists()


def test_initialize_report_bundle_creates_optional_nidm(tmp_path: Path) -> None:
    report_root = initialize_report_bundle(tmp_path / "report", include_nidm=True)

    assert bundle_paths(report_root) == EXPECTED_BUNDLE_PATHS | {"provenance/nidm"}


def test_scaffolded_run_command_initializes_bundle(tmp_path: Path) -> None:
    report_root = tmp_path / "report"

    completed = subprocess.run(
        [sys.executable, "clawneuro.py", "run", "dandi-fetch", "--output", str(report_root)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0
    assert "Initialized scaffold report bundle:" in completed.stdout
    assert bundle_paths(report_root) == EXPECTED_BUNDLE_PATHS
