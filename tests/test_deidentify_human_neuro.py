from __future__ import annotations

import json
from pathlib import Path
import shutil

import deidentify_human_neuro
from output_contract import initialize_report_bundle


EXPECTED_DEIDENTIFY_ARTIFACTS = {
    "figures",
    "provenance",
    "provenance/dataset_manifest.json",
    "provenance/deidentify_human_neuro.json",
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
    "tables/deidentify_summary.json",
}


def bundle_paths(report_root: Path) -> set[str]:
    return {
        path.relative_to(report_root).as_posix()
        for path in report_root.rglob("*")
    }


def make_eeg_bids_root(tmp_path: Path, *, name: str = "Synthetic EEG Example") -> Path:
    dataset_root = tmp_path / "dataset"
    (dataset_root / "sub-01" / "eeg").mkdir(parents=True)
    (dataset_root / "dataset_description.json").write_text(
        json.dumps({"Name": name, "BIDSVersion": "1.8.0"}),
        encoding="utf-8",
    )
    (dataset_root / "participants.tsv").write_text(
        "participant_id\nsub-01\n",
        encoding="utf-8",
    )
    (dataset_root / "sub-01" / "eeg" / "sub-01_task-rest_eeg.fif").write_text(
        "",
        encoding="utf-8",
    )
    (dataset_root / "sub-01" / "eeg" / "sub-01_task-rest_eeg.json").write_text(
        json.dumps({"TaskName": "rest"}),
        encoding="utf-8",
    )
    return dataset_root


def make_anat_bids_root(
    tmp_path: Path,
    *,
    include_landmarks: bool,
    name: str = "Synthetic Anat Example",
) -> Path:
    dataset_root = tmp_path / "dataset"
    (dataset_root / "sub-01" / "anat").mkdir(parents=True)
    (dataset_root / "dataset_description.json").write_text(
        json.dumps({"Name": name, "BIDSVersion": "1.8.0"}),
        encoding="utf-8",
    )
    (dataset_root / "sub-01" / "anat" / "sub-01_T1w.nii.gz").write_text(
        "",
        encoding="utf-8",
    )
    sidecar_payload = {"Modality": "MR"}
    if include_landmarks:
        sidecar_payload["AnatomicalLandmarkCoordinates"] = {
            "LPA": [0.0, 0.0, 0.0],
            "NAS": [1.0, 1.0, 1.0],
            "RPA": [2.0, 2.0, 2.0],
        }
    (dataset_root / "sub-01" / "anat" / "sub-01_T1w.json").write_text(
        json.dumps(sidecar_payload),
        encoding="utf-8",
    )
    return dataset_root


def make_func_bids_root(tmp_path: Path) -> Path:
    dataset_root = tmp_path / "dataset"
    (dataset_root / "sub-01" / "func").mkdir(parents=True)
    (dataset_root / "dataset_description.json").write_text(
        json.dumps({"Name": "Synthetic fMRI Example", "BIDSVersion": "1.8.0"}),
        encoding="utf-8",
    )
    (dataset_root / "sub-01" / "func" / "sub-01_task-rest_bold.nii.gz").write_text(
        "",
        encoding="utf-8",
    )
    (dataset_root / "sub-01" / "func" / "sub-01_task-rest_bold.json").write_text(
        json.dumps({"TaskName": "rest"}),
        encoding="utf-8",
    )
    return dataset_root


class DummyMNEBIDSModule:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def anonymize_dataset(
        self,
        *,
        bids_root_in: str,
        bids_root_out: str,
        daysback: str,
        subject_mapping: dict[str, str],
        datatypes: list[str],
        random_state: int,
    ) -> None:
        self.calls.append(
            {
                "bids_root_in": bids_root_in,
                "bids_root_out": bids_root_out,
                "daysback": daysback,
                "subject_mapping": subject_mapping,
                "datatypes": datatypes,
                "random_state": random_state,
            }
        )
        shutil.copytree(bids_root_in, bids_root_out)
        destination_root = Path(bids_root_out)
        dataset_description_path = destination_root / "dataset_description.json"
        dataset_description = json.loads(dataset_description_path.read_text(encoding="utf-8"))
        dataset_description["Name"] = f"{dataset_description['Name']} (de-identified)"
        dataset_description_path.write_text(
            json.dumps(dataset_description),
            encoding="utf-8",
        )
        print("Synthetic anonymization completed.")


def test_deidentify_human_neuro_eeg_success_writes_expected_artifacts(
    tmp_path: Path, monkeypatch
) -> None:
    dataset_root = make_eeg_bids_root(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")
    dummy_module = DummyMNEBIDSModule()

    monkeypatch.setattr(
        deidentify_human_neuro,
        "load_mne_bids_module",
        lambda: (dummy_module, None),
    )

    run_record, exit_code = deidentify_human_neuro.run_deidentify_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        claw_command=["python3", "clawneuro.py", "run", "deidentify-human-neuro"],
    )

    expected_destination = (
        report_root.resolve().parent / "deidentified" / "synthetic-eeg-example-deidentified"
    ).resolve()
    summary = json.loads(
        (report_root / "tables" / "deidentify_summary.json").read_text(encoding="utf-8")
    )
    provenance = json.loads(
        (report_root / "provenance" / "deidentify_human_neuro.json").read_text(encoding="utf-8")
    )
    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 0
    assert run_record["status"] == "passed"
    assert bundle_paths(report_root) == EXPECTED_DEIDENTIFY_ARTIFACTS
    assert expected_destination.exists()
    assert summary["destination_root"] == str(expected_destination)
    assert summary["supported_datatypes"] == ["eeg"]
    assert summary["subject_count"] == 1
    assert dummy_module.calls[0]["subject_mapping"] == {"01": "001"}
    assert dummy_module.calls[0]["datatypes"] == ["eeg"]
    assert provenance["operation"]["parameters"]["subject_mapping"] == "<withheld deterministic mapping>"
    assert "sub-01" not in report_text


def test_deidentify_human_neuro_anat_success_records_review_warning(
    tmp_path: Path, monkeypatch
) -> None:
    dataset_root = make_anat_bids_root(tmp_path, include_landmarks=True)
    report_root = initialize_report_bundle(tmp_path / "report")
    dummy_module = DummyMNEBIDSModule()

    monkeypatch.setattr(
        deidentify_human_neuro,
        "load_mne_bids_module",
        lambda: (dummy_module, None),
    )

    run_record, exit_code = deidentify_human_neuro.run_deidentify_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        claw_command=["python3", "clawneuro.py", "run", "deidentify-human-neuro"],
    )

    summary = json.loads(
        (report_root / "tables" / "deidentify_summary.json").read_text(encoding="utf-8")
    )
    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 0
    assert run_record["status"] == "passed_with_warnings"
    assert summary["supported_datatypes"] == ["anat"]
    assert summary["anatomical_landmark_ready_count"] == 1
    assert "Visually review the defaced anatomical MRI outputs before public sharing." in report_text


def test_deidentify_human_neuro_unsupported_datatype_fails_before_copy(
    tmp_path: Path,
) -> None:
    dataset_root = make_func_bids_root(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")

    run_record, exit_code = deidentify_human_neuro.run_deidentify_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        claw_command=["python3", "clawneuro.py", "run", "deidentify-human-neuro"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 1
    assert run_record["status"] == "failed"
    assert "unsupported datatypes: func" in report_text
    assert not (report_root.resolve().parent / "deidentified").exists()


def test_deidentify_human_neuro_anat_without_landmarks_fails_with_manual_review_path(
    tmp_path: Path,
) -> None:
    dataset_root = make_anat_bids_root(tmp_path, include_landmarks=False)
    report_root = initialize_report_bundle(tmp_path / "report")

    run_record, exit_code = deidentify_human_neuro.run_deidentify_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        claw_command=["python3", "clawneuro.py", "run", "deidentify-human-neuro"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 1
    assert run_record["status"] == "failed"
    assert "pydeface" in report_text
    assert "Anatomical files missing landmarks: 1" in report_text


def test_deidentify_human_neuro_missing_mne_bids_dependency_returns_two(
    tmp_path: Path, monkeypatch
) -> None:
    dataset_root = make_eeg_bids_root(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        deidentify_human_neuro,
        "load_mne_bids_module",
        lambda: (None, "MNE-BIDS is not installed. Install the core dependency `mne-bids` to run deidentify-human-neuro."),
    )

    run_record, exit_code = deidentify_human_neuro.run_deidentify_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        claw_command=["python3", "clawneuro.py", "run", "deidentify-human-neuro"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert "MNE-BIDS is not installed." in report_text


def test_deidentify_human_neuro_nonempty_destination_returns_two(
    tmp_path: Path,
) -> None:
    dataset_root = make_eeg_bids_root(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")
    destination_root = tmp_path / "existing-destination"
    destination_root.mkdir()
    (destination_root / "existing.txt").write_text("occupied\n", encoding="utf-8")

    run_record, exit_code = deidentify_human_neuro.run_deidentify_workflow(
        input_value=str(dataset_root),
        report_root=report_root,
        demo_requested=False,
        destination_value=str(destination_root),
        claw_command=["python3", "clawneuro.py", "run", "deidentify-human-neuro"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert "already exists and is not empty" in report_text
