from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Dict, List, Optional

from pynwb import NWBFile, NWBHDF5IO
from pynwb.file import Subject

import nwb_convert_validate
from output_contract import initialize_report_bundle


EXPECTED_NWB_ARTIFACTS = {
    "figures",
    "provenance",
    "provenance/dataset_manifest.json",
    "provenance/nwb_convert_validate.json",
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
    "tables/nwb_convert_validate_summary.json",
}


def bundle_paths(report_root: Path) -> set[str]:
    return {
        path.relative_to(report_root).as_posix()
        for path in report_root.rglob("*")
    }


def write_clean_nwb(
    path: Path,
    *,
    identifier: str = "synthetic-nwb",
    session_description: str = "Synthetic NWB validation session",
    session_start_time: str = "2024-01-01T12:00:00+00:00",
    session_id: str = "session-1",
    lab: str = "Test Lab",
    institution: str = "Test Institute",
    subject_payload: Optional[Dict[str, str]] = None,
) -> None:
    nwbfile = NWBFile(
        session_description=session_description,
        identifier=identifier,
        session_start_time=datetime.fromisoformat(session_start_time),
        session_id=session_id,
        experimenter=("Person, Test",),
        lab=lab,
        institution=institution,
        experiment_description="Synthetic dataset for NWB validation testing",
        related_publications=("doi:10.1000/test",),
        keywords=["synthetic"],
        notes="Synthetic notes",
    )
    subject_payload = subject_payload or {
        "subject_id": "sub-01",
        "species": "Mus musculus",
        "sex": "U",
        "age": "P90D",
        "description": "synthetic subject",
    }
    nwbfile.subject = Subject(**subject_payload)
    with NWBHDF5IO(path, "w") as io:
        io.write(nwbfile)


def make_clean_nwb_file(tmp_path: Path) -> Path:
    nwb_path = tmp_path / "synthetic.nwb"
    write_clean_nwb(nwb_path)
    return nwb_path


def make_spikeglx_root(tmp_path: Path) -> Path:
    spikeglx_root = tmp_path / "spikeglx"
    spikeglx_root.mkdir(parents=True)
    (spikeglx_root / "sample_g0_t0.imec0.ap.meta").write_text(
        "imSampRate=30000\n",
        encoding="utf-8",
    )
    return spikeglx_root


def write_config(path: Path, payload: dict) -> Path:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


class DummySpikeGLXConverter:
    calls: List[dict] = []

    def __init__(self, *, folder_path: str, streams: Optional[List[str]] = None) -> None:
        self.folder_path = folder_path
        self.streams = streams or []

    def get_metadata(self) -> dict:
        return {
            "NWBFile": {
                "session_id": "default-session",
                "experimenter": ["Person, Test"],
                "experiment_description": "Synthetic conversion metadata",
                "keywords": ["synthetic"],
                "related_publications": ["doi:10.1000/test"],
            }
        }

    def run_conversion(
        self,
        *,
        nwbfile_path: str,
        metadata: dict,
        overwrite: bool,
        conversion_options: dict,
    ) -> None:
        DummySpikeGLXConverter.calls.append(
            {
                "folder_path": self.folder_path,
                "streams": list(self.streams),
                "nwbfile_path": nwbfile_path,
                "metadata": metadata,
                "overwrite": overwrite,
                "conversion_options": conversion_options,
            }
        )
        nwbfile_metadata = metadata["NWBFile"]
        write_clean_nwb(
            Path(nwbfile_path),
            identifier=nwbfile_metadata["identifier"],
            session_description=nwbfile_metadata["session_description"],
            session_start_time=nwbfile_metadata["session_start_time"],
            session_id=nwbfile_metadata.get("session_id", "session-1"),
            lab=nwbfile_metadata.get("lab", "Test Lab"),
            institution=nwbfile_metadata.get("institution", "Test Institute"),
            subject_payload=metadata.get("Subject"),
        )


def test_nwb_convert_validate_existing_nwb_success_writes_expected_artifacts(
    tmp_path: Path,
) -> None:
    nwb_path = make_clean_nwb_file(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")

    run_record, exit_code = nwb_convert_validate.run_nwb_convert_validate_workflow(
        input_value=str(nwb_path),
        report_root=report_root,
        demo_requested=False,
        config_value=None,
        claw_command=["python3", "clawneuro.py", "run", "nwb-convert-validate"],
    )

    summary = json.loads(
        (report_root / "tables" / "nwb_convert_validate_summary.json").read_text(
            encoding="utf-8"
        )
    )
    manifest = json.loads(
        (report_root / "provenance" / "dataset_manifest.json").read_text(encoding="utf-8")
    )

    assert exit_code == 0
    assert run_record["status"] == "passed"
    assert bundle_paths(report_root) == EXPECTED_NWB_ARTIFACTS
    assert summary["input_mode"] == "existing_nwb"
    assert summary["pynwb_error_count"] == 0
    assert summary["inspector_message_count"] == 0
    assert manifest["datasets"][0]["standard"] == "NWB"


def test_nwb_convert_validate_spikeglx_conversion_uses_deterministic_output_path(
    tmp_path: Path, monkeypatch
) -> None:
    DummySpikeGLXConverter.calls = []
    spikeglx_root = make_spikeglx_root(tmp_path)
    config_path = write_config(
        tmp_path / "conversion.json",
        {
            "source_format": "spikeglx",
            "nwbfile": {
                "session_description": "SpikeGLX synthetic conversion",
                "identifier": "Spike Run 01",
                "session_start_time": "2024-01-01T12:00:00+00:00",
                "session_id": "spike-session-1",
                "lab": "Conversion Lab",
                "institution": "Conversion Institute",
            },
            "subject": {
                "subject_id": "sub-02",
                "species": "Mus musculus",
                "sex": "U",
                "age": "P90D",
                "description": "converted subject",
            },
            "conversion_options": {"streams": ["imec0.ap"]},
        },
    )
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        nwb_convert_validate,
        "load_spikeglx_converter",
        lambda: (DummySpikeGLXConverter, None),
    )

    run_record, exit_code = nwb_convert_validate.run_nwb_convert_validate_workflow(
        input_value=str(spikeglx_root),
        report_root=report_root,
        demo_requested=False,
        config_value=str(config_path),
        claw_command=["python3", "clawneuro.py", "run", "nwb-convert-validate"],
    )

    expected_output = (report_root.resolve().parent / "nwb" / "spike-run-01.nwb").resolve()
    summary = json.loads(
        (report_root / "tables" / "nwb_convert_validate_summary.json").read_text(
            encoding="utf-8"
        )
    )
    manifest = json.loads(
        (report_root / "provenance" / "dataset_manifest.json").read_text(encoding="utf-8")
    )
    commands_text = (report_root / "reproducibility" / "commands.sh").read_text(
        encoding="utf-8"
    )

    assert exit_code == 0
    assert run_record["status"] == "passed"
    assert bundle_paths(report_root) == EXPECTED_NWB_ARTIFACTS
    assert expected_output.exists()
    assert summary["input_mode"] == "spikeglx"
    assert summary["converted"] is True
    assert summary["output_nwb_path"] == str(expected_output)
    assert summary["streams_requested"] == ["imec0.ap"]
    assert len(manifest["datasets"]) == 2
    assert manifest["datasets"][0]["standard"] == "SpikeGLX"
    assert manifest["datasets"][1]["standard"] == "NWB"
    assert DummySpikeGLXConverter.calls[0]["streams"] == ["imec0.ap"]
    assert "SpikeGLXConverterPipe" in commands_text


def test_nwb_convert_validate_unsupported_raw_directory_returns_two(tmp_path: Path) -> None:
    raw_root = tmp_path / "unsupported"
    raw_root.mkdir()
    (raw_root / "notes.txt").write_text("not spikeglx\n", encoding="utf-8")
    report_root = initialize_report_bundle(tmp_path / "report")

    run_record, exit_code = nwb_convert_validate.run_nwb_convert_validate_workflow(
        input_value=str(raw_root),
        report_root=report_root,
        demo_requested=False,
        config_value=None,
        claw_command=["python3", "clawneuro.py", "run", "nwb-convert-validate"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert "reviewed SpikeGLX folder signatures" in report_text


def test_nwb_convert_validate_spikeglx_requires_config(tmp_path: Path) -> None:
    spikeglx_root = make_spikeglx_root(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")

    run_record, exit_code = nwb_convert_validate.run_nwb_convert_validate_workflow(
        input_value=str(spikeglx_root),
        report_root=report_root,
        demo_requested=False,
        config_value=None,
        claw_command=["python3", "clawneuro.py", "run", "nwb-convert-validate"],
    )

    result = json.loads((report_root / "result.json").read_text(encoding="utf-8"))

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert "requires --config" in result["message"]


def test_nwb_convert_validate_rejects_non_timezone_session_start_time(
    tmp_path: Path,
) -> None:
    spikeglx_root = make_spikeglx_root(tmp_path)
    config_path = write_config(
        tmp_path / "bad-config.json",
        {
            "source_format": "spikeglx",
            "nwbfile": {
                "session_description": "Bad config",
                "identifier": "bad-config",
                "session_start_time": "2024-01-01T12:00:00",
            },
        },
    )
    report_root = initialize_report_bundle(tmp_path / "report")

    run_record, exit_code = nwb_convert_validate.run_nwb_convert_validate_workflow(
        input_value=str(spikeglx_root),
        report_root=report_root,
        demo_requested=False,
        config_value=str(config_path),
        claw_command=["python3", "clawneuro.py", "run", "nwb-convert-validate"],
    )

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert "timezone-aware" in run_record["message"]


def test_nwb_convert_validate_missing_neuroconv_dependency_returns_two(
    tmp_path: Path, monkeypatch
) -> None:
    spikeglx_root = make_spikeglx_root(tmp_path)
    config_path = write_config(
        tmp_path / "conversion.json",
        {
            "source_format": "spikeglx",
            "nwbfile": {
                "session_description": "SpikeGLX synthetic conversion",
                "identifier": "Spike Run 01",
                "session_start_time": "2024-01-01T12:00:00+00:00",
            },
        },
    )
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        nwb_convert_validate,
        "load_spikeglx_converter",
        lambda: (None, "NeuroConv with SpikeGLX support is not installed."),
    )

    run_record, exit_code = nwb_convert_validate.run_nwb_convert_validate_workflow(
        input_value=str(spikeglx_root),
        report_root=report_root,
        demo_requested=False,
        config_value=str(config_path),
        claw_command=["python3", "clawneuro.py", "run", "nwb-convert-validate"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert "NeuroConv with SpikeGLX support is not installed." in report_text


def test_nwb_convert_validate_schema_validation_failure_returns_one(
    tmp_path: Path, monkeypatch
) -> None:
    nwb_path = make_clean_nwb_file(tmp_path)
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        nwb_convert_validate,
        "run_pynwb_validation",
        lambda nwb_path_value: (
            [{"name": "TestSchemaError", "reason": "schema failure", "location": "/acquisition"}],
            None,
        ),
    )
    monkeypatch.setattr(
        nwb_convert_validate,
        "run_nwb_inspector",
        lambda nwb_path_value: ([], None),
    )

    run_record, exit_code = nwb_convert_validate.run_nwb_convert_validate_workflow(
        input_value=str(nwb_path),
        report_root=report_root,
        demo_requested=False,
        config_value=None,
        claw_command=["python3", "clawneuro.py", "run", "nwb-convert-validate"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 1
    assert run_record["status"] == "failed"
    assert "TestSchemaError" in report_text


def test_nwb_convert_validate_demo_is_documentation_only(tmp_path: Path) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    run_record, exit_code = nwb_convert_validate.run_nwb_convert_validate_workflow(
        input_value=None,
        report_root=report_root,
        demo_requested=True,
        config_value=None,
        claw_command=["python3", "clawneuro.py", "run", "nwb-convert-validate", "--demo"],
    )

    summary = json.loads(
        (report_root / "tables" / "nwb_convert_validate_summary.json").read_text(
            encoding="utf-8"
        )
    )
    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert summary["demo_reference"]["accession"] == "000623"
    assert "DANDI 000623" in report_text
