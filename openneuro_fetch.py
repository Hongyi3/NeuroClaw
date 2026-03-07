#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import platform
import re
import shlex
import shutil
import site
import subprocess
import sys
import sysconfig
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from output_contract import initialize_report_bundle


SUCCESS_EXIT_CODE = 0
FETCH_ERROR_EXIT_CODE = 1
TOOLING_ERROR_EXIT_CODE = 2

DEMO_ACCESSION = "ds000246"
ACCESSION_PATTERN = re.compile(r"^ds\d{6}$")

SUMMARY_RELATIVE_PATH = "tables/openneuro_fetch_summary.json"
PROVENANCE_RELATIVE_PATH = "provenance/openneuro_fetch.json"


def run_from_args(args: Any) -> int:
    if not args.output:
        print(
            "openneuro-fetch requires --output so ClawNeuro can write the canonical report bundle.",
            file=sys.stderr,
        )
        return TOOLING_ERROR_EXIT_CODE

    report_root = initialize_report_bundle(args.output)
    claw_command = [sys.executable, *sys.argv]
    run_record, exit_code = run_fetch_workflow(
        input_value=args.input,
        report_root=report_root,
        demo_requested=bool(getattr(args, "demo", False)),
        destination_value=getattr(args, "destination", None),
        snapshot=normalize_snapshot(getattr(args, "snapshot", None)),
        hydrate_annex=bool(getattr(args, "hydrate_annex", False)),
        claw_command=claw_command,
    )

    print(
        f"openneuro-fetch completed with status {run_record['status']} "
        f"and wrote {report_root}"
    )
    return exit_code


def run_fetch_workflow(
    *,
    input_value: Optional[str],
    report_root: Path,
    demo_requested: bool,
    destination_value: Optional[str],
    snapshot: Optional[str],
    hydrate_annex: bool,
    claw_command: Sequence[str],
) -> Tuple[Dict[str, Any], int]:
    started_at = now_utc()
    accession, input_error = resolve_accession(input_value=input_value, demo_requested=demo_requested)
    destination_root, destination_error = resolve_destination(
        accession=accession,
        destination_value=destination_value,
        report_root=report_root,
    )

    tool_paths = {
        "openneuro": resolve_executable("openneuro"),
        "git": resolve_executable("git"),
        "datalad": resolve_executable("datalad"),
        "git-annex": resolve_executable("git-annex"),
    }

    command_records: List[Dict[str, Any]] = []
    warnings: List[str] = []
    failure_message: Optional[str] = None
    tooling_message: Optional[str] = None

    if input_error:
        tooling_message = input_error
    elif destination_error:
        tooling_message = destination_error
    elif not tool_paths["openneuro"]:
        tooling_message = (
            "No OpenNeuro CLI executable was found. Install `openneuro` and ensure it is on PATH."
        )
    elif not tool_paths["git"]:
        tooling_message = (
            "No git executable was found. openneuro-fetch requires git to record snapshot provenance."
        )
    elif hydrate_annex and not (tool_paths["datalad"] or tool_paths["git-annex"]):
        tooling_message = (
            "Annex hydration was requested but neither `datalad` nor `git-annex` is available. "
            "Install one of these tools or rerun without --hydrate-annex."
        )

    dataset_description: Dict[str, Any] = {}
    hydration_tool = choose_hydration_tool(tool_paths=tool_paths, hydrate_annex=hydrate_annex)

    if tooling_message is None and accession is not None and destination_root is not None:
        download_command = [tool_paths["openneuro"], "download", accession, str(destination_root)]
        download_result = execute_phase(
            phase="download",
            command=download_command,
            uses_network=True,
        )
        command_records.append(download_result)

        if download_result.get("tool_error"):
            tooling_message = str(download_result["tool_error"])
        elif download_result["returncode"] != 0:
            failure_message = command_failure_message(
                "OpenNeuro download failed",
                download_result,
            )
        elif not destination_root.exists():
            failure_message = (
                "OpenNeuro download reported success but did not create the requested destination "
                f"{destination_root}."
            )

    if (
        tooling_message is None
        and failure_message is None
        and snapshot
        and destination_root is not None
        and tool_paths["git"]
    ):
        verify_result = execute_phase(
            phase="verify_snapshot",
            command=[tool_paths["git"], "rev-parse", "-q", "--verify", f"refs/tags/{snapshot}"],
            cwd=destination_root,
            uses_network=False,
        )
        command_records.append(verify_result)
        if verify_result.get("tool_error"):
            tooling_message = str(verify_result["tool_error"])
        elif verify_result["returncode"] != 0:
            failure_message = (
                f"Requested snapshot `{snapshot}` was not found as a git tag in the downloaded "
                "OpenNeuro checkout."
            )
        else:
            checkout_result = execute_phase(
                phase="checkout_snapshot",
                command=[tool_paths["git"], "checkout", snapshot],
                cwd=destination_root,
                uses_network=False,
            )
            command_records.append(checkout_result)
            if checkout_result.get("tool_error"):
                tooling_message = str(checkout_result["tool_error"])
            elif checkout_result["returncode"] != 0:
                failure_message = command_failure_message(
                    f"Unable to check out snapshot `{snapshot}`",
                    checkout_result,
                )

    if (
        tooling_message is None
        and failure_message is None
        and hydrate_annex
        and hydration_tool is not None
        and destination_root is not None
    ):
        hydrate_result = execute_phase(
            phase="hydrate_annex",
            command=[hydration_tool["executable"], "get", "."],
            cwd=destination_root,
            uses_network=True,
        )
        command_records.append(hydrate_result)
        if hydrate_result.get("tool_error"):
            tooling_message = str(hydrate_result["tool_error"])
        elif hydrate_result["returncode"] != 0:
            failure_message = command_failure_message(
                f"Unable to hydrate annexed content with {hydration_tool['name']}",
                hydrate_result,
            )

    git_state = empty_git_state(snapshot)
    if (
        tooling_message is None
        and failure_message is None
        and destination_root is not None
        and destination_root.exists()
        and tool_paths["git"]
    ):
        git_state, git_warnings, git_error, inspection_records = inspect_checkout(
            destination_root=destination_root,
            git_executable=tool_paths["git"],
            requested_snapshot=snapshot,
        )
        command_records.extend(inspection_records)
        warnings.extend(git_warnings)
        if git_error:
            if git_error.get("kind") == "tooling":
                tooling_message = git_error["message"]
            else:
                failure_message = git_error["message"]

    if destination_root is not None and destination_root.exists():
        dataset_description, metadata_warnings = load_dataset_description(destination_root)
        warnings.extend(metadata_warnings)

    summary = build_summary(
        accession=accession,
        input_value=input_value,
        demo_requested=demo_requested,
        destination_root=destination_root,
        snapshot=snapshot,
        hydrate_annex=hydrate_annex,
        hydration_tool=hydration_tool,
        git_state=git_state,
        dataset_description=dataset_description,
        warnings=warnings,
        command_records=command_records,
    )

    status, exit_code, primary_message = determine_status(
        tooling_message=tooling_message,
        failure_message=failure_message,
        warnings=warnings,
    )
    next_actions = build_next_actions(
        status=status,
        primary_message=primary_message,
        destination_root=destination_root,
        hydrate_annex=hydrate_annex,
        command_records=command_records,
        warnings=warnings,
    )

    completed_at = now_utc()
    run_record = {
        "skill": "openneuro-fetch",
        "status": status,
        "message": primary_message,
        "input": {
            "raw": input_value,
            "accession": accession,
            "demo_requested": demo_requested,
            "destination": str(destination_root) if destination_root else None,
            "requested_snapshot": snapshot,
            "hydrate_annex": hydrate_annex,
        },
        "artifacts": {
            "report": "report.md",
            "result": "result.json",
            "qc": "qc.json",
            "summary": SUMMARY_RELATIVE_PATH,
            "provenance": PROVENANCE_RELATIVE_PATH,
            "dataset_manifest": "provenance/dataset_manifest.json",
            "analysis_log": "reproducibility/analysis_log.md",
        },
        "started_at_utc": started_at,
        "completed_at_utc": completed_at,
        "exit_code": exit_code,
        "summary": summary,
        "next_actions": next_actions,
    }

    write_skill_outputs(
        report_root=report_root,
        run_record=run_record,
        summary=summary,
        command_records=command_records,
        warnings=warnings,
        claw_command=claw_command,
        tool_paths=tool_paths,
        primary_message=primary_message,
        started_at=started_at,
        completed_at=completed_at,
    )
    return run_record, exit_code


def resolve_accession(
    *, input_value: Optional[str], demo_requested: bool
) -> Tuple[Optional[str], Optional[str]]:
    if demo_requested and not input_value:
        return DEMO_ACCESSION, None

    if not input_value:
        return (
            None,
            (
                "openneuro-fetch requires an OpenNeuro accession via --input, or use --demo to "
                f"fetch the reviewable smoke dataset {DEMO_ACCESSION}."
            ),
        )

    accession = input_value.strip()
    if not ACCESSION_PATTERN.match(accession):
        return (
            None,
            (
                "OpenNeuro accession values must look like `ds000246`. "
                f"Received {input_value!r}."
            ),
        )
    return accession, None


def resolve_destination(
    *,
    accession: Optional[str],
    destination_value: Optional[str],
    report_root: Path,
) -> Tuple[Optional[Path], Optional[str]]:
    if not accession:
        return None, None

    if destination_value:
        destination_root = Path(destination_value).expanduser()
    else:
        destination_root = report_root.resolve().parent / "datasets" / accession

    destination_root = destination_root.resolve()
    if destination_root.exists() and destination_root.is_file():
        return None, f"Destination {destination_root} is a file. Provide a directory path instead."

    if destination_root.exists() and any(destination_root.iterdir()):
        return (
            None,
            (
                f"Destination {destination_root} already exists and is not empty. "
                "Choose a fresh location or remove the previous checkout before rerunning."
            ),
        )

    destination_root.parent.mkdir(parents=True, exist_ok=True)
    return destination_root, None


def inspect_checkout(
    *,
    destination_root: Path,
    git_executable: str,
    requested_snapshot: Optional[str],
) -> Tuple[Dict[str, Any], List[str], Optional[Dict[str, str]], List[Dict[str, Any]]]:
    warnings: List[str] = []
    command_records: List[Dict[str, Any]] = []
    git_state = empty_git_state(requested_snapshot)

    head_result = execute_phase(
        phase="inspect_commit",
        command=[git_executable, "rev-parse", "HEAD"],
        cwd=destination_root,
        uses_network=False,
    )
    command_records.append(head_result)
    if head_result.get("tool_error"):
        return git_state, warnings, {"kind": "tooling", "message": str(head_result["tool_error"])}, command_records
    if head_result["returncode"] != 0:
        return (
            git_state,
            warnings,
            {
                "kind": "fetch",
                "message": command_failure_message(
                    "Unable to resolve the downloaded checkout commit hash",
                    head_result,
                ),
            },
            command_records,
        )
    git_state["commit_hash"] = head_result["stdout"].strip() or None

    tags_result = execute_phase(
        phase="inspect_tags",
        command=[git_executable, "tag", "--points-at", "HEAD"],
        cwd=destination_root,
        uses_network=False,
    )
    command_records.append(tags_result)
    if tags_result.get("tool_error"):
        warnings.append(str(tags_result["tool_error"]))
    elif tags_result["returncode"] != 0:
        warnings.append("Unable to list git tags that point at the downloaded checkout HEAD.")
    else:
        git_state["head_tags"] = sorted(
            line.strip()
            for line in tags_result["stdout"].splitlines()
            if line.strip()
        )

    remote_result = execute_phase(
        phase="inspect_remote",
        command=[git_executable, "remote", "get-url", "origin"],
        cwd=destination_root,
        uses_network=False,
    )
    command_records.append(remote_result)
    if remote_result.get("tool_error"):
        warnings.append(str(remote_result["tool_error"]))
    elif remote_result["returncode"] != 0:
        warnings.append("Unable to resolve the `origin` remote URL for the downloaded checkout.")
    else:
        git_state["remote_url"] = remote_result["stdout"].strip() or None

    git_state["resolved_snapshot"] = determine_resolved_snapshot(
        requested_snapshot=requested_snapshot,
        head_tags=git_state["head_tags"],
    )
    return git_state, warnings, None, command_records


def load_dataset_description(destination_root: Path) -> Tuple[Dict[str, Any], List[str]]:
    warnings: List[str] = []
    dataset_description_path = destination_root / "dataset_description.json"
    if not dataset_description_path.exists():
        return {}, ["Downloaded checkout is missing dataset_description.json."]

    try:
        dataset_description = json.loads(dataset_description_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {}, [f"dataset_description.json is not valid JSON: {exc}"]

    if not isinstance(dataset_description, dict):
        return {}, ["dataset_description.json must contain a JSON object at the dataset root."]
    return dataset_description, warnings


def build_summary(
    *,
    accession: Optional[str],
    input_value: Optional[str],
    demo_requested: bool,
    destination_root: Optional[Path],
    snapshot: Optional[str],
    hydrate_annex: bool,
    hydration_tool: Optional[Dict[str, str]],
    git_state: Dict[str, Any],
    dataset_description: Dict[str, Any],
    warnings: Sequence[str],
    command_records: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    network_actions = [record for record in command_records if record["uses_network"]]
    return {
        "accession": accession,
        "raw_input": input_value,
        "demo_requested": demo_requested,
        "destination_root": str(destination_root) if destination_root else None,
        "requested_snapshot": snapshot,
        "resolved_snapshot": git_state.get("resolved_snapshot"),
        "resolved_commit": git_state.get("commit_hash"),
        "head_tags": git_state.get("head_tags", []),
        "remote_url": git_state.get("remote_url"),
        "dataset_name": dataset_description.get("Name"),
        "bids_version": dataset_description.get("BIDSVersion"),
        "hydrate_annex": hydrate_annex,
        "hydration_tool": hydration_tool.get("name") if hydration_tool else None,
        "hydration_status": determine_hydration_status(
            hydrate_annex=hydrate_annex,
            hydration_tool=hydration_tool,
            command_records=command_records,
        ),
        "network_action_count": len(network_actions),
        "warnings": list(warnings),
    }


def determine_status(
    *,
    tooling_message: Optional[str],
    failure_message: Optional[str],
    warnings: Sequence[str],
) -> Tuple[str, int, str]:
    if tooling_message:
        return "tooling_error", TOOLING_ERROR_EXIT_CODE, tooling_message
    if failure_message:
        return "failed", FETCH_ERROR_EXIT_CODE, failure_message
    if warnings:
        return (
            "passed_with_warnings",
            SUCCESS_EXIT_CODE,
            f"OpenNeuro fetch completed with {len(warnings)} metadata/provenance warning(s).",
        )
    return "passed", SUCCESS_EXIT_CODE, "OpenNeuro fetch completed successfully."


def build_next_actions(
    *,
    status: str,
    primary_message: str,
    destination_root: Optional[Path],
    hydrate_annex: bool,
    command_records: Sequence[Dict[str, Any]],
    warnings: Sequence[str],
) -> List[str]:
    if status == "tooling_error":
        return [
            primary_message,
            "Install the required archive tools and rerun openneuro-fetch.",
            "Keep archive access explicit and local-first by fetching into a fresh destination directory.",
        ]

    if status == "failed":
        return [
            primary_message,
            "Inspect provenance/openneuro_fetch.json for the executed archive and git commands.",
            "Retry the fetch in a fresh destination after correcting the reported OpenNeuro, git, or hydration problem.",
        ]

    actions = []
    if destination_root is not None:
        actions.append(
            f"Run bids-validate on `{destination_root}` before routing into downstream BIDS workflows."
        )
    if not hydrate_annex:
        actions.append(
            "If downstream tools need annexed file content, rerun with --hydrate-annex or hydrate the checkout with `datalad get .` or `git-annex get .`."
        )
    if warnings:
        actions.append("Review report.md for metadata and provenance warnings before claiming a frozen benchmark input.")
    actions.append("Retain this report bundle as the provenance record for the archive fetch.")
    return actions


def write_skill_outputs(
    *,
    report_root: Path,
    run_record: Dict[str, Any],
    summary: Dict[str, Any],
    command_records: Sequence[Dict[str, Any]],
    warnings: Sequence[str],
    claw_command: Sequence[str],
    tool_paths: Dict[str, Optional[str]],
    primary_message: str,
    started_at: str,
    completed_at: str,
) -> None:
    provenance_path = report_root / PROVENANCE_RELATIVE_PATH
    summary_path = report_root / SUMMARY_RELATIVE_PATH
    network_actions = [record for record in command_records if record["uses_network"]]

    write_json(summary_path, summary)
    write_json(
        provenance_path,
        {
            "skill": "openneuro-fetch",
            "status": run_record["status"],
            "message": primary_message,
            "started_at_utc": started_at,
            "completed_at_utc": completed_at,
            "tools": tool_paths,
            "commands": list(command_records),
            "network_actions": network_actions,
            "summary": summary,
            "warnings": list(warnings),
        },
    )
    write_json(report_root / "result.json", run_record)
    write_json(
        report_root / "qc.json",
        {
            "archive_fetch": {
                "status": run_record["status"],
                "accession": summary["accession"],
                "requested_snapshot": summary["requested_snapshot"],
                "resolved_snapshot": summary["resolved_snapshot"],
                "resolved_commit": summary["resolved_commit"],
                "hydration_status": summary["hydration_status"],
                "network_action_count": summary["network_action_count"],
                "warning_count": len(warnings),
            }
        },
    )
    write_json(
        report_root / "provenance" / "dataset_manifest.json",
        build_dataset_manifest(summary),
    )
    write_text(
        report_root / "report.md",
        render_report(
            run_record=run_record,
            summary=summary,
            warnings=warnings,
            network_actions=network_actions,
            primary_message=primary_message,
        ),
    )
    write_text(
        report_root / "reproducibility" / "commands.sh",
        render_commands(claw_command=claw_command, command_records=command_records),
    )
    write_text(
        report_root / "reproducibility" / "environment.yml",
        render_environment_yaml(tool_paths=tool_paths),
    )
    write_text(
        report_root / "reproducibility" / "analysis_log.md",
        render_analysis_log(
            run_record=run_record,
            summary=summary,
            warnings=warnings,
            started_at=started_at,
            completed_at=completed_at,
        ),
    )
    write_checksums(report_root)


def build_dataset_manifest(summary: Dict[str, Any]) -> Dict[str, Any]:
    destination_root = summary.get("destination_root")
    if not destination_root or not Path(destination_root).exists():
        return {"datasets": []}

    return {
        "datasets": [
            {
                "name": summary.get("dataset_name") or summary.get("accession"),
                "standard": "BIDS",
                "source": "OpenNeuro",
                "kind": "openneuro-checkout",
                "accession": summary.get("accession"),
                "path": destination_root,
                "requested_snapshot": summary.get("requested_snapshot"),
                "resolved_snapshot": summary.get("resolved_snapshot"),
                "resolved_commit": summary.get("resolved_commit"),
                "remote_url": summary.get("remote_url"),
                "bids_version": summary.get("bids_version"),
                "hydration_status": summary.get("hydration_status"),
            }
        ]
    }


def render_report(
    *,
    run_record: Dict[str, Any],
    summary: Dict[str, Any],
    warnings: Sequence[str],
    network_actions: Sequence[Dict[str, Any]],
    primary_message: str,
) -> str:
    lines = [
        "# openneuro-fetch report",
        "",
        "## Fetch Outcome",
        f"- Status: `{run_record['status']}`",
        f"- Message: {primary_message}",
        f"- Accession: `{summary.get('accession')}`",
        f"- Destination: `{summary.get('destination_root')}`",
        f"- Requested snapshot: `{summary.get('requested_snapshot') or 'latest published checkout'}`",
        f"- Resolved snapshot: `{summary.get('resolved_snapshot') or 'unresolved'}`",
        f"- Resolved commit: `{summary.get('resolved_commit') or 'unresolved'}`",
        f"- Hydration status: `{summary.get('hydration_status')}`",
        "",
        "## Archive Summary",
        f"- Dataset name: {summary.get('dataset_name') or 'unknown'}",
        f"- Declared BIDS version: {summary.get('bids_version') or 'unknown'}",
        f"- Origin remote: {summary.get('remote_url') or 'unknown'}",
        f"- HEAD tags: {format_list(summary.get('head_tags', []))}",
        "",
        "## Network Actions",
    ]

    if network_actions:
        for action in network_actions:
            lines.append(
                f"- `{action['phase']}`: `{shell_join(action['command'])}` "
                f"(return code: {action['returncode']})"
            )
    else:
        lines.append("- No network actions were executed.")

    if warnings:
        lines.extend(["", "## Warnings"])
        for warning in warnings:
            lines.append(f"- {warning}")

    lines.extend(["", "## Next Actions"])
    for action in run_record.get("next_actions", []):
        lines.append(f"- {action}")
    lines.append("")
    return "\n".join(lines)


def render_commands(claw_command: Sequence[str], command_records: Sequence[Dict[str, Any]]) -> str:
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", "", "# ClawNeuro invocation"]
    lines.append(shell_join(claw_command))
    lines.extend(["", "# Archive and provenance commands"])
    if command_records:
        for record in command_records:
            lines.append(shell_join(record["command"]))
    else:
        lines.append("# No archive commands were executed.")
    lines.append("")
    return "\n".join(lines)


def render_environment_yaml(tool_paths: Dict[str, Optional[str]]) -> str:
    lines = [
        "runtime:",
        f"  python_executable: {json.dumps(sys.executable)}",
        f"  python_version: {json.dumps(sys.version.split()[0])}",
        f"  platform: {json.dumps(platform.platform())}",
        "tools:",
    ]
    for name, executable in tool_paths.items():
        normalized_name = name.replace("-", "_")
        lines.extend(
            [
                f"  {normalized_name}:",
                f"    executable: {json.dumps(executable)}",
            ]
        )
    return "\n".join(lines) + "\n"


def render_analysis_log(
    *,
    run_record: Dict[str, Any],
    summary: Dict[str, Any],
    warnings: Sequence[str],
    started_at: str,
    completed_at: str,
) -> str:
    lines = [
        "# Analysis Log",
        "",
        f"- Started: {started_at}",
        f"- Completed: {completed_at}",
        f"- Skill: {run_record['skill']}",
        f"- Status: {run_record['status']}",
        f"- Message: {run_record['message']}",
        f"- Accession: {summary.get('accession')}",
        f"- Destination: {summary.get('destination_root')}",
        f"- Requested snapshot: {summary.get('requested_snapshot') or 'none'}",
        f"- Resolved snapshot: {summary.get('resolved_snapshot') or 'none'}",
        f"- Resolved commit: {summary.get('resolved_commit') or 'none'}",
        f"- Hydration status: {summary.get('hydration_status')}",
        f"- Network action count: {summary.get('network_action_count')}",
    ]
    if warnings:
        lines.append(f"- Warnings: {len(warnings)}")
    return "\n".join(lines) + "\n"


def choose_hydration_tool(
    *, tool_paths: Dict[str, Optional[str]], hydrate_annex: bool
) -> Optional[Dict[str, str]]:
    if not hydrate_annex:
        return None
    if tool_paths.get("datalad"):
        return {"name": "datalad", "executable": str(tool_paths["datalad"])}
    if tool_paths.get("git-annex"):
        return {"name": "git-annex", "executable": str(tool_paths["git-annex"])}
    return None


def determine_hydration_status(
    *,
    hydrate_annex: bool,
    hydration_tool: Optional[Dict[str, str]],
    command_records: Sequence[Dict[str, Any]],
) -> str:
    if not hydrate_annex:
        return "not_requested"
    if not hydration_tool:
        return "requested_but_unavailable"
    for record in command_records:
        if record["phase"] != "hydrate_annex":
            continue
        if record.get("tool_error") or record["returncode"] != 0:
            return "failed"
        return "hydrated"
    return "requested_not_executed"


def determine_resolved_snapshot(
    *, requested_snapshot: Optional[str], head_tags: Sequence[str]
) -> Optional[str]:
    if requested_snapshot:
        return requested_snapshot
    if head_tags:
        return str(head_tags[0])
    return None


def execute_phase(
    *,
    phase: str,
    command: Sequence[str],
    cwd: Optional[Path] = None,
    uses_network: bool,
) -> Dict[str, Any]:
    result = run_command(command=command, cwd=cwd)
    result["phase"] = phase
    result["uses_network"] = uses_network
    return result


def run_command(command: Sequence[str], cwd: Optional[Path] = None) -> Dict[str, Any]:
    try:
        completed = subprocess.run(
            [str(part) for part in command],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return {
            "command": [str(part) for part in command],
            "cwd": str(cwd) if cwd else None,
            "returncode": None,
            "stdout": "",
            "stderr": str(exc),
            "tool_error": f"Unable to execute `{shell_join(command)}`: {exc}",
        }

    return {
        "command": [str(part) for part in command],
        "cwd": str(cwd) if cwd else None,
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "tool_error": None,
    }


def command_failure_message(prefix: str, result: Dict[str, Any]) -> str:
    details = result.get("stderr") or result.get("stdout") or "no command output captured"
    return f"{prefix}. Command `{shell_join(result['command'])}` returned {result['returncode']}: {details.strip()}"


def resolve_executable(name: str) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    for directory in candidate_script_directories():
        candidate = directory / name
        if candidate.exists() and candidate.is_file():
            return str(candidate)
    return None


def candidate_script_directories() -> List[Path]:
    directories: List[Path] = []
    raw_candidates = [
        Path(sys.executable).resolve().parent,
        Path(sysconfig.get_path("scripts")),
        Path(site.USER_BASE) / "bin",
        Path.home() / ".deno" / "bin",
        Path.home() / ".local" / "bin",
    ]
    seen = set()
    for directory in raw_candidates:
        key = str(directory)
        if key in seen:
            continue
        seen.add(key)
        directories.append(directory)
    return directories


def normalize_snapshot(snapshot: Optional[str]) -> Optional[str]:
    if snapshot is None:
        return None
    value = str(snapshot).strip()
    return value or None


def empty_git_state(requested_snapshot: Optional[str]) -> Dict[str, Any]:
    return {
        "commit_hash": None,
        "head_tags": [],
        "remote_url": None,
        "resolved_snapshot": requested_snapshot,
    }


def write_checksums(report_root: Path) -> None:
    checksum_path = report_root / "reproducibility" / "checksums.sha256"
    entries = []
    for path in sorted(report_root.rglob("*")):
        if path.is_dir():
            continue
        if path == checksum_path:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        entries.append(f"{digest}  {path.relative_to(report_root).as_posix()}")
    write_text(checksum_path, "\n".join(entries) + ("\n" if entries else ""))


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def format_list(values: Sequence[Any]) -> str:
    if not values:
        return "none"
    return ", ".join(str(value) for value in values)


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def shell_join(parts: Sequence[Any]) -> str:
    if not parts:
        return ""
    return " ".join(shlex.quote(str(part)) for part in parts)
