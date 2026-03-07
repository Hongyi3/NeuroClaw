from __future__ import annotations

import json
from pathlib import Path

import bids_validate
from output_contract import initialize_report_bundle


EXPECTED_BIDS_ARTIFACTS = {
    "figures",
    "provenance",
    "provenance/bids_validator.json",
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
    "tables/bids_summary.json",
}


def bundle_paths(report_root: Path) -> set[str]:
    return {
        path.relative_to(report_root).as_posix()
        for path in report_root.rglob("*")
    }


def make_bids_root(tmp_path: Path) -> Path:
    dataset_root = tmp_path / "dataset"
    (dataset_root / "sub-01" / "ses-01" / "func").mkdir(parents=True)
    (dataset_root / "dataset_description.json").write_text(
        json.dumps(
            {
                "Name": "Synthetic Example",
                "BIDSVersion": "1.8.0",
            }
        ),
        encoding="utf-8",
    )
    (dataset_root / "README").write_text("Synthetic test dataset\n", encoding="utf-8")
    (dataset_root / "participants.tsv").write_text(
        "participant_id\nsub-01\n", encoding="utf-8"
    )
    (dataset_root / "sub-01" / "ses-01" / "func" / "sub-01_ses-01_task-rest_bold.nii.gz").write_text(
        "",
        encoding="utf-8",
    )
    (dataset_root / "sub-01" / "ses-01" / "func" / "sub-01_ses-01_task-rest_bold.json").write_text(
        json.dumps({"TaskName": "rest"}),
        encoding="utf-8",
    )
    return dataset_root


def mocked_validator_result(*, error: bool) -> dict:
    issues = []
    returncode = 0
    if error:
        issues = [
            {
                "code": "README_FILE_MISSING",
                "severity": "error",
                "location": "/dataset_description.json",
                "issueMessage": "README file is required for this synthetic failure.",
            }
        ]
        returncode = 1

    payload = {
        "issues": {
            "issues": issues,
            "codeMessages": {
                "README_FILE_MISSING": "README file is required for this synthetic failure."
            },
        },
        "summary": {
            "subjects": ["01"],
            "sessions": ["01"],
            "tasks": ["rest"],
            "modalities": ["MRI"],
            "secondaryModalities": ["MRI_Functional"],
            "totalFiles": 5,
            "size": 128,
            "dataTypes": ["func"],
            "schemaVersion": "1.2.1",
        },
    }
    return {
        "executable": "/mock/bin/bids-validator",
        "command": ["/mock/bin/bids-validator", "/tmp/dataset", "--format", "json"],
        "returncode": returncode,
        "stdout": json.dumps(payload),
        "stderr": "",
        "payload": payload,
        "summary": payload["summary"],
        "tool_error": None,
    }


def test_bids_validate_success_writes_expected_artifacts(
    tmp_path: Path, monkeypatch
) -> None:
    dataset_root = make_bids_root(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        bids_validate,
        "run_validator",
        lambda dataset_root_path: mocked_validator_result(error=False),
    )

    run_record, exit_code = bids_validate.run_validation_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        claw_command=["python3", "clawneuro.py", "run", "bids-validate"],
    )

    assert exit_code == 0
    assert run_record["status"] == "passed"
    assert bundle_paths(report_root) == EXPECTED_BIDS_ARTIFACTS

    result = json.loads((report_root / "result.json").read_text(encoding="utf-8"))
    summary = json.loads(
        (report_root / "tables" / "bids_summary.json").read_text(encoding="utf-8")
    )
    qc = json.loads((report_root / "qc.json").read_text(encoding="utf-8"))
    validator = json.loads(
        (report_root / "provenance" / "bids_validator.json").read_text(encoding="utf-8")
    )

    assert result["status"] == "passed"
    assert summary["dataset_name"] == "Synthetic Example"
    assert summary["subjects"] == ["01"]
    assert summary["sessions"] == ["01"]
    assert summary["tasks"] == ["rest"]
    assert summary["datatypes"] == ["func"]
    assert summary["modalities"] == ["MRI"]
    assert qc["structural_validation"]["error_count"] == 0
    assert validator["payload"]["summary"]["totalFiles"] == 5


def test_bids_validate_validation_failure_returns_one_and_preserves_bundle(
    tmp_path: Path, monkeypatch
) -> None:
    dataset_root = make_bids_root(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        bids_validate,
        "run_validator",
        lambda dataset_root_path: mocked_validator_result(error=True),
    )

    run_record, exit_code = bids_validate.run_validation_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        claw_command=["python3", "clawneuro.py", "run", "bids-validate"],
    )

    assert exit_code == 1
    assert run_record["status"] == "failed"
    assert bundle_paths(report_root) == EXPECTED_BIDS_ARTIFACTS

    report_text = (report_root / "report.md").read_text(encoding="utf-8")
    qc = json.loads((report_root / "qc.json").read_text(encoding="utf-8"))

    assert "README_FILE_MISSING" in report_text
    assert qc["structural_validation"]["error_count"] == 1


def test_bids_validate_missing_validator_dependency_returns_two(
    tmp_path: Path, monkeypatch
) -> None:
    dataset_root = make_bids_root(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        bids_validate,
        "run_validator",
        lambda dataset_root_path: {
            "executable": None,
            "command": None,
            "returncode": None,
            "stdout": "",
            "stderr": "",
            "payload": bids_validate.empty_validator_payload(),
            "summary": {},
            "tool_error": "No BIDS validator executable was found.",
        },
    )

    run_record, exit_code = bids_validate.run_validation_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        claw_command=["python3", "clawneuro.py", "run", "bids-validate"],
    )

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert bundle_paths(report_root) == EXPECTED_BIDS_ARTIFACTS

    report_text = (report_root / "report.md").read_text(encoding="utf-8")
    validator = json.loads(
        (report_root / "provenance" / "bids_validator.json").read_text(encoding="utf-8")
    )

    assert "No BIDS validator executable was found." in report_text
    assert validator["tool_error"] == "No BIDS validator executable was found."


def test_bids_validate_invalid_input_path_returns_two(tmp_path: Path) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")
    missing_path = tmp_path / "missing-dataset"

    run_record, exit_code = bids_validate.run_validation_workflow(
        input_value=str(missing_path),
        report_root=report_root,
        demo_requested=False,
        claw_command=["python3", "clawneuro.py", "run", "bids-validate"],
    )

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert bundle_paths(report_root) == EXPECTED_BIDS_ARTIFACTS

    result = json.loads((report_root / "result.json").read_text(encoding="utf-8"))
    summary = json.loads(
        (report_root / "tables" / "bids_summary.json").read_text(encoding="utf-8")
    )

    assert "local BIDS root" in result["message"]
    assert summary["dataset_root"] == str(missing_path)
