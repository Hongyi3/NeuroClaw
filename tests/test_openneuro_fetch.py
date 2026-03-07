from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Sequence

import openneuro_fetch
from output_contract import initialize_report_bundle


EXPECTED_OPENNEURO_ARTIFACTS = {
    "figures",
    "provenance",
    "provenance/dataset_manifest.json",
    "provenance/openneuro_fetch.json",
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
    "tables/openneuro_fetch_summary.json",
}


def bundle_paths(report_root: Path) -> set[str]:
    return {
        path.relative_to(report_root).as_posix()
        for path in report_root.rglob("*")
    }


def mock_command_result(
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    returncode: int = 0,
    stdout: str = "",
    stderr: str = "",
    tool_error: Optional[str] = None,
) -> dict:
    return {
        "command": [str(part) for part in command],
        "cwd": str(cwd) if cwd else None,
        "returncode": returncode,
        "stdout": stdout,
        "stderr": stderr,
        "tool_error": tool_error,
    }


def make_resolver(*, include_datalad: bool = False, include_git_annex: bool = False):
    executables = {
        "openneuro": "/mock/bin/openneuro",
        "git": "/mock/bin/git",
        "datalad": "/mock/bin/datalad" if include_datalad else None,
        "git-annex": "/mock/bin/git-annex" if include_git_annex else None,
    }

    def resolver(name: str) -> Optional[str]:
        return executables.get(name)

    return resolver


def make_command_stub(
    *,
    commit: str = "abc123def456",
    head_tags: Optional[list[str]] = None,
    remote_url: str = "https://github.com/OpenNeuroDatasets/ds000246.git",
    download_returncode: int = 0,
    download_stdout: str = "downloaded\n",
    download_stderr: str = "",
    verify_snapshot_returncode: int = 0,
    checkout_returncode: int = 0,
    hydrate_returncode: int = 0,
    include_dataset_description: bool = True,
) -> callable:
    if head_tags is None:
        head_tags = []

    def runner(command: Sequence[str], cwd: Optional[Path] = None) -> dict:
        parts = [str(part) for part in command]
        executable = parts[0]

        if executable == "/mock/bin/openneuro":
            destination_root = Path(parts[3])
            if download_returncode == 0:
                destination_root.mkdir(parents=True, exist_ok=True)
                if include_dataset_description:
                    (destination_root / "dataset_description.json").write_text(
                        json.dumps(
                            {
                                "Name": "Synthetic OpenNeuro Example",
                                "BIDSVersion": "1.8.0",
                            }
                        ),
                        encoding="utf-8",
                    )
            return mock_command_result(
                parts,
                returncode=download_returncode,
                stdout=download_stdout,
                stderr=download_stderr,
            )

        if executable == "/mock/bin/git":
            if parts[1:5] == ["rev-parse", "-q", "--verify", f"refs/tags/{parts[-1].split('/')[-1]}"]:
                return mock_command_result(
                    parts,
                    cwd=cwd,
                    returncode=verify_snapshot_returncode,
                    stdout=(parts[-1].split("/")[-1] + "\n") if verify_snapshot_returncode == 0 else "",
                    stderr="" if verify_snapshot_returncode == 0 else "missing tag\n",
                )

            if parts[1:3] == ["checkout", parts[-1]]:
                return mock_command_result(
                    parts,
                    cwd=cwd,
                    returncode=checkout_returncode,
                    stdout="HEAD is now at synthetic snapshot\n" if checkout_returncode == 0 else "",
                    stderr="" if checkout_returncode == 0 else "checkout failed\n",
                )

            if parts[1:3] == ["rev-parse", "HEAD"]:
                return mock_command_result(parts, cwd=cwd, stdout=f"{commit}\n")

            if parts[1:3] == ["tag", "--points-at"]:
                stdout = "\n".join(head_tags)
                if stdout:
                    stdout = stdout + "\n"
                return mock_command_result(parts, cwd=cwd, stdout=stdout)

            if parts[1:4] == ["remote", "get-url", "origin"]:
                return mock_command_result(parts, cwd=cwd, stdout=f"{remote_url}\n")

        if executable == "/mock/bin/datalad":
            return mock_command_result(
                parts,
                cwd=cwd,
                returncode=hydrate_returncode,
                stdout="hydrated\n" if hydrate_returncode == 0 else "",
                stderr="" if hydrate_returncode == 0 else "hydrate failed\n",
            )

        if executable == "/mock/bin/git-annex":
            return mock_command_result(
                parts,
                cwd=cwd,
                returncode=hydrate_returncode,
                stdout="hydrated\n" if hydrate_returncode == 0 else "",
                stderr="" if hydrate_returncode == 0 else "hydrate failed\n",
            )

        raise AssertionError(f"Unexpected command: {parts}")

    return runner


def test_openneuro_fetch_success_writes_expected_artifacts(
    tmp_path: Path, monkeypatch
) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(openneuro_fetch, "resolve_executable", make_resolver())
    monkeypatch.setattr(
        openneuro_fetch,
        "run_command",
        make_command_stub(head_tags=["1.0.0"]),
    )

    run_record, exit_code = openneuro_fetch.run_fetch_workflow(
        input_value="ds000246",
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        snapshot=None,
        hydrate_annex=False,
        claw_command=["python3", "clawneuro.py", "run", "openneuro-fetch"],
    )

    assert exit_code == 0
    assert run_record["status"] == "passed"
    assert bundle_paths(report_root) == EXPECTED_OPENNEURO_ARTIFACTS

    result = json.loads((report_root / "result.json").read_text(encoding="utf-8"))
    summary = json.loads(
        (report_root / "tables" / "openneuro_fetch_summary.json").read_text(encoding="utf-8")
    )
    provenance = json.loads(
        (report_root / "provenance" / "openneuro_fetch.json").read_text(encoding="utf-8")
    )
    manifest = json.loads(
        (report_root / "provenance" / "dataset_manifest.json").read_text(encoding="utf-8")
    )

    expected_destination = (report_root.resolve().parent / "datasets" / "ds000246").resolve()
    assert result["status"] == "passed"
    assert summary["accession"] == "ds000246"
    assert summary["destination_root"] == str(expected_destination)
    assert summary["resolved_commit"] == "abc123def456"
    assert summary["resolved_snapshot"] == "1.0.0"
    assert summary["network_action_count"] == 1
    assert provenance["network_actions"][0]["phase"] == "download"
    assert manifest["datasets"][0]["accession"] == "ds000246"
    assert manifest["datasets"][0]["source"] == "OpenNeuro"


def test_openneuro_fetch_snapshot_pinning_records_requested_and_resolved_snapshot(
    tmp_path: Path, monkeypatch
) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(openneuro_fetch, "resolve_executable", make_resolver())
    monkeypatch.setattr(
        openneuro_fetch,
        "run_command",
        make_command_stub(head_tags=["2.0.0"]),
    )

    run_record, exit_code = openneuro_fetch.run_fetch_workflow(
        input_value="ds000247",
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        snapshot="2.0.0",
        hydrate_annex=False,
        claw_command=["python3", "clawneuro.py", "run", "openneuro-fetch"],
    )

    commands_text = (report_root / "reproducibility" / "commands.sh").read_text(encoding="utf-8")
    summary = json.loads(
        (report_root / "tables" / "openneuro_fetch_summary.json").read_text(encoding="utf-8")
    )

    assert exit_code == 0
    assert run_record["status"] == "passed"
    assert summary["requested_snapshot"] == "2.0.0"
    assert summary["resolved_snapshot"] == "2.0.0"
    assert "git checkout 2.0.0" in commands_text


def test_openneuro_fetch_hydrate_annex_uses_datalad_when_available(
    tmp_path: Path, monkeypatch
) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        openneuro_fetch,
        "resolve_executable",
        make_resolver(include_datalad=True),
    )
    monkeypatch.setattr(
        openneuro_fetch,
        "run_command",
        make_command_stub(head_tags=["1.0.0"]),
    )

    run_record, exit_code = openneuro_fetch.run_fetch_workflow(
        input_value="ds000246",
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        snapshot=None,
        hydrate_annex=True,
        claw_command=["python3", "clawneuro.py", "run", "openneuro-fetch"],
    )

    provenance = json.loads(
        (report_root / "provenance" / "openneuro_fetch.json").read_text(encoding="utf-8")
    )
    summary = json.loads(
        (report_root / "tables" / "openneuro_fetch_summary.json").read_text(encoding="utf-8")
    )

    assert exit_code == 0
    assert run_record["status"] == "passed"
    assert summary["hydration_status"] == "hydrated"
    assert summary["hydration_tool"] == "datalad"
    assert summary["network_action_count"] == 2
    assert [action["phase"] for action in provenance["network_actions"]] == [
        "download",
        "hydrate_annex",
    ]


def test_openneuro_fetch_missing_openneuro_dependency_returns_two(
    tmp_path: Path, monkeypatch
) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(
        openneuro_fetch,
        "resolve_executable",
        lambda name: "/mock/bin/git" if name == "git" else None,
    )

    run_record, exit_code = openneuro_fetch.run_fetch_workflow(
        input_value="ds000246",
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        snapshot=None,
        hydrate_annex=False,
        claw_command=["python3", "clawneuro.py", "run", "openneuro-fetch"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert bundle_paths(report_root) == EXPECTED_OPENNEURO_ARTIFACTS
    assert "No OpenNeuro CLI executable was found." in report_text


def test_openneuro_fetch_invalid_accession_returns_two(tmp_path: Path) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    run_record, exit_code = openneuro_fetch.run_fetch_workflow(
        input_value="dataset-1",
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        snapshot=None,
        hydrate_annex=False,
        claw_command=["python3", "clawneuro.py", "run", "openneuro-fetch"],
    )

    result = json.loads((report_root / "result.json").read_text(encoding="utf-8"))

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert "must look like `ds000246`" in result["message"]


def test_openneuro_fetch_download_failure_returns_one(
    tmp_path: Path, monkeypatch
) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(openneuro_fetch, "resolve_executable", make_resolver())
    monkeypatch.setattr(
        openneuro_fetch,
        "run_command",
        make_command_stub(
            download_returncode=1,
            download_stderr="API key required\n",
            include_dataset_description=False,
        ),
    )

    run_record, exit_code = openneuro_fetch.run_fetch_workflow(
        input_value="ds000246",
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        snapshot=None,
        hydrate_annex=False,
        claw_command=["python3", "clawneuro.py", "run", "openneuro-fetch"],
    )

    report_text = (report_root / "report.md").read_text(encoding="utf-8")
    provenance = json.loads(
        (report_root / "provenance" / "openneuro_fetch.json").read_text(encoding="utf-8")
    )

    assert exit_code == 1
    assert run_record["status"] == "failed"
    assert "API key required" in report_text
    assert provenance["commands"][0]["returncode"] == 1


def test_openneuro_fetch_hydration_without_supported_tool_returns_two(
    tmp_path: Path, monkeypatch
) -> None:
    report_root = initialize_report_bundle(tmp_path / "report")

    monkeypatch.setattr(openneuro_fetch, "resolve_executable", make_resolver())

    run_record, exit_code = openneuro_fetch.run_fetch_workflow(
        input_value="ds000246",
        report_root=report_root,
        demo_requested=False,
        destination_value=None,
        snapshot=None,
        hydrate_annex=True,
        claw_command=["python3", "clawneuro.py", "run", "openneuro-fetch"],
    )

    summary = json.loads(
        (report_root / "tables" / "openneuro_fetch_summary.json").read_text(encoding="utf-8")
    )

    assert exit_code == 2
    assert run_record["status"] == "tooling_error"
    assert summary["hydration_status"] == "requested_but_unavailable"
    assert "neither `datalad` nor `git-annex` is available" in run_record["message"]
