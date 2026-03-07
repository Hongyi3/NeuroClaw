#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import importlib.metadata as importlib_metadata
import json
from pathlib import Path
import platform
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
VALIDATION_ERROR_EXIT_CODE = 1
TOOLING_ERROR_EXIT_CODE = 2

SUMMARY_RELATIVE_PATH = "tables/bids_summary.json"
VALIDATOR_RELATIVE_PATH = "provenance/bids_validator.json"


def run_from_args(args: Any) -> int:
    if not args.output:
        print(
            "bids-validate requires --output so ClawNeuro can write the canonical report bundle.",
            file=sys.stderr,
        )
        return TOOLING_ERROR_EXIT_CODE

    report_root = initialize_report_bundle(args.output)
    claw_command = [sys.executable, *sys.argv]

    run_record, exit_code = run_validation_workflow(
        input_value=args.input,
        report_root=report_root,
        demo_requested=bool(getattr(args, "demo", False)),
        claw_command=claw_command,
    )

    print(
        f"bids-validate completed with status {run_record['status']} "
        f"and wrote {report_root}"
    )
    return exit_code


def run_validation_workflow(
    *,
    input_value: Optional[str],
    report_root: Path,
    demo_requested: bool,
    claw_command: Sequence[str],
) -> Tuple[Dict[str, Any], int]:
    started_at = now_utc()
    dataset_root, dataset_description, input_error = inspect_input(input_value, demo_requested)
    validator_result = empty_validator_result()
    dataset_summary = empty_dataset_summary(input_value, dataset_root, dataset_description)
    pybids_import_error: Optional[str] = None

    if dataset_root is not None:
        dataset_summary, pybids_import_error = summarize_dataset(
            dataset_root, dataset_description, validator_result.get("summary")
        )

    if input_error is None and dataset_root is not None:
        validator_result = run_validator(dataset_root)
        dataset_summary, pybids_import_error = summarize_dataset(
            dataset_root, dataset_description, validator_result.get("summary")
        )

    status, exit_code, primary_message = determine_status(
        input_error=input_error,
        pybids_import_error=pybids_import_error,
        validator_result=validator_result,
    )

    issue_summary = build_issue_summary(validator_result)
    next_actions = build_next_actions(
        status=status,
        input_error=input_error,
        pybids_import_error=pybids_import_error,
        validator_result=validator_result,
        issue_summary=issue_summary,
    )

    completed_at = now_utc()
    run_record = {
        "skill": "bids-validate",
        "status": status,
        "message": primary_message,
        "input": {
            "raw": input_value,
            "dataset_root": str(dataset_root) if dataset_root else None,
            "demo_requested": demo_requested,
        },
        "artifacts": {
            "report": "report.md",
            "result": "result.json",
            "qc": "qc.json",
            "summary": SUMMARY_RELATIVE_PATH,
            "validator": VALIDATOR_RELATIVE_PATH,
            "dataset_manifest": "provenance/dataset_manifest.json",
            "analysis_log": "reproducibility/analysis_log.md",
        },
        "started_at_utc": started_at,
        "completed_at_utc": completed_at,
        "exit_code": exit_code,
        "validator": {
            "executable": validator_result.get("executable"),
            "command": validator_result.get("command"),
            "returncode": validator_result.get("returncode"),
            "tool_error": validator_result.get("tool_error"),
            "error_count": issue_summary["error_count"],
            "warning_count": issue_summary["warning_count"],
        },
        "dataset_summary": dataset_summary,
        "next_actions": next_actions,
    }

    write_skill_outputs(
        report_root=report_root,
        run_record=run_record,
        dataset_summary=dataset_summary,
        issue_summary=issue_summary,
        validator_result=validator_result,
        claw_command=claw_command,
        primary_message=primary_message,
        started_at=started_at,
        completed_at=completed_at,
    )
    return run_record, exit_code


def inspect_input(
    input_value: Optional[str], demo_requested: bool
) -> Tuple[Optional[Path], Dict[str, Any], Optional[str]]:
    if demo_requested and not input_value:
        return (
            None,
            {},
            (
                "Demo mode for bids-validate is documentation-only in issue 0004. "
                "Prepare a local OpenNeuro ds000246 checkout with openneuro-fetch and "
                "then rerun bids-validate with --input <local-bids-root>."
            ),
        )

    if not input_value:
        return (
            None,
            {},
            (
                "bids-validate currently accepts only a local BIDS root via --input. "
                "If you want to start from an OpenNeuro accession, use openneuro-fetch first."
            ),
        )

    dataset_root = Path(input_value).expanduser()
    if not dataset_root.exists():
        return (
            None,
            {},
            (
                f"Input {input_value!r} was not found. bids-validate currently accepts only "
                "an existing local BIDS root. Use openneuro-fetch to materialize public "
                "OpenNeuro accessions before validation."
            ),
        )

    if not dataset_root.is_dir():
        return (
            None,
            {},
            f"Input {str(dataset_root)!r} is not a directory. bids-validate expects a BIDS root directory.",
        )

    dataset_description_path = dataset_root / "dataset_description.json"
    if not dataset_description_path.exists():
        return (
            dataset_root.resolve(),
            {},
            (
                f"{dataset_root} is missing dataset_description.json and does not look like a BIDS root. "
                "Point bids-validate at the dataset root directory, not an inner modality folder."
            ),
        )

    try:
        dataset_description = json.loads(dataset_description_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return (
            dataset_root.resolve(),
            {},
            f"dataset_description.json is not valid JSON: {exc}",
        )

    if not isinstance(dataset_description, dict):
        return (
            dataset_root.resolve(),
            {},
            "dataset_description.json must contain a JSON object at the BIDS root.",
        )

    return dataset_root.resolve(), dataset_description, None


def summarize_dataset(
    dataset_root: Path,
    dataset_description: Dict[str, Any],
    validator_summary: Optional[Dict[str, Any]],
) -> Tuple[Dict[str, Any], Optional[str]]:
    summary = empty_dataset_summary(str(dataset_root), dataset_root, dataset_description)
    if validator_summary:
        summary["modalities"] = sorted(unique_strings(validator_summary.get("modalities", [])))
        summary["secondary_modalities"] = sorted(
            unique_strings(validator_summary.get("secondaryModalities", []))
        )
        summary["total_files"] = validator_summary.get("totalFiles")
        summary["size_bytes"] = validator_summary.get("size")
        summary["validator_subjects"] = sorted(unique_strings(validator_summary.get("subjects", [])))
        summary["validator_sessions"] = sorted(unique_strings(validator_summary.get("sessions", [])))
        summary["validator_tasks"] = sorted(unique_strings(validator_summary.get("tasks", [])))
        summary["validator_datatypes"] = sorted(
            unique_strings(validator_summary.get("dataTypes", []))
        )

    try:
        from bids.layout import BIDSLayout
    except ImportError:
        return summary, "PyBIDS is not installed. Install the core dependency `pybids` to emit metadata summaries."

    try:
        layout = BIDSLayout(str(dataset_root), validate=False)
        summary["subjects"] = sorted(layout.get(return_type="id", target="subject"))
        summary["sessions"] = sorted(layout.get(return_type="id", target="session"))
        summary["tasks"] = sorted(layout.get(return_type="id", target="task"))
        summary["datatypes"] = sorted(layout.get(return_type="id", target="datatype"))
    except Exception as exc:  # pragma: no cover - defensive against upstream parser differences
        summary["summary_error"] = f"PyBIDS could not index the dataset: {exc}"

    if not summary["datatypes"]:
        summary["datatypes"] = list(summary.get("validator_datatypes", []))
    return summary, None


def run_validator(dataset_root: Path) -> Dict[str, Any]:
    executable = resolve_validator_executable()
    if executable is None:
        return {
            "executable": None,
            "command": None,
            "returncode": None,
            "stdout": "",
            "stderr": "",
            "payload": empty_validator_payload(),
            "summary": {},
            "tool_error": (
                "No BIDS validator executable was found. Install `bids-validator-deno` "
                "or ensure `bids-validator` is available on PATH."
            ),
        }

    command = [executable, str(dataset_root), "--format", "json"]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return {
            "executable": executable,
            "command": command,
            "returncode": None,
            "stdout": "",
            "stderr": str(exc),
            "payload": empty_validator_payload(),
            "summary": {},
            "tool_error": f"Unable to execute the BIDS validator: {exc}",
        }

    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        return {
            "executable": executable,
            "command": command,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "payload": empty_validator_payload(),
            "summary": {},
            "tool_error": (
                "The BIDS validator did not emit JSON output that ClawNeuro could parse. "
                f"JSON decode error: {exc}"
            ),
        }

    summary = payload.get("summary", {})
    if not isinstance(summary, dict):
        summary = {}

    return {
        "executable": executable,
        "command": command,
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "payload": payload,
        "summary": summary,
        "tool_error": None,
    }


def resolve_validator_executable() -> Optional[str]:
    candidate_names = ("bids-validator", "bids-validator-deno")
    for name in candidate_names:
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
    ]
    seen = set()
    for directory in raw_candidates:
        if not directory:
            continue
        key = str(directory)
        if key in seen:
            continue
        seen.add(key)
        directories.append(directory)
    return directories


def determine_status(
    *,
    input_error: Optional[str],
    pybids_import_error: Optional[str],
    validator_result: Dict[str, Any],
) -> Tuple[str, int, str]:
    if input_error:
        return "tooling_error", TOOLING_ERROR_EXIT_CODE, input_error

    if pybids_import_error:
        return "tooling_error", TOOLING_ERROR_EXIT_CODE, pybids_import_error

    if validator_result.get("tool_error"):
        return "tooling_error", TOOLING_ERROR_EXIT_CODE, str(validator_result["tool_error"])

    issue_summary = build_issue_summary(validator_result)
    if issue_summary["error_count"] > 0:
        return (
            "failed",
            VALIDATION_ERROR_EXIT_CODE,
            f"BIDS validation reported {issue_summary['error_count']} structural error(s).",
        )

    if issue_summary["warning_count"] > 0:
        return (
            "passed_with_warnings",
            SUCCESS_EXIT_CODE,
            f"BIDS validation passed without errors but reported {issue_summary['warning_count']} warning(s).",
        )

    return "passed", SUCCESS_EXIT_CODE, "BIDS validation passed without structural errors or warnings."


def build_issue_summary(validator_result: Dict[str, Any], limit: int = 5) -> Dict[str, Any]:
    payload = validator_result.get("payload") or {}
    issues_root = payload.get("issues", {})
    if not isinstance(issues_root, dict):
        issues_root = {}
    code_messages = issues_root.get("codeMessages", {})
    if not isinstance(code_messages, dict):
        code_messages = {}

    raw_issues = issues_root.get("issues", [])
    if not isinstance(raw_issues, list):
        raw_issues = []

    normalized_issues = []
    error_count = 0
    warning_count = 0
    info_count = 0
    for issue in raw_issues:
        if not isinstance(issue, dict):
            continue
        severity = str(issue.get("severity", "unknown"))
        code = issue.get("code")
        if severity == "error":
            error_count += 1
        elif severity == "warning":
            warning_count += 1
        else:
            info_count += 1

        message = issue.get("issueMessage") or code_messages.get(code) or ""
        normalized_issues.append(
            {
                "severity": severity,
                "code": code,
                "location": issue.get("location"),
                "subcode": issue.get("subCode"),
                "message": message,
            }
        )

    return {
        "error_count": error_count,
        "warning_count": warning_count,
        "info_count": info_count,
        "issues": normalized_issues,
        "top_issues": normalized_issues[:limit],
    }


def build_next_actions(
    *,
    status: str,
    input_error: Optional[str],
    pybids_import_error: Optional[str],
    validator_result: Dict[str, Any],
    issue_summary: Dict[str, Any],
) -> List[str]:
    if input_error:
        return [
            input_error,
            "Provide a local dataset root that contains dataset_description.json at the top level.",
            "If the source is an OpenNeuro accession, run openneuro-fetch first and validate the downloaded snapshot locally.",
        ]

    if pybids_import_error:
        return [
            pybids_import_error,
            "Install the core dependency set from pyproject.toml so PyBIDS is available in the runtime environment.",
            "Rerun bids-validate after dependency installation to emit the machine-readable metadata summary.",
        ]

    if validator_result.get("tool_error"):
        return [
            str(validator_result["tool_error"]),
            "Install the BIDS validator and ensure its executable is discoverable as `bids-validator` or `bids-validator-deno`.",
            "Rerun bids-validate once the validator is available to capture structured issue output.",
        ]

    if status == "failed":
        return [
            f"Address the {issue_summary['error_count']} structural error(s) listed in provenance/bids_validator.json before downstream analysis.",
            "Rerun bids-validate after fixing the reported BIDS violations.",
            "Treat warnings as recommended follow-up once structural errors are resolved.",
        ]

    if status == "passed_with_warnings":
        return [
            f"Review the {issue_summary['warning_count']} warning(s) in provenance/bids_validator.json and improve recommended metadata where practical.",
            "This dataset passed structural validation and can proceed to downstream BIDS-aware workflows.",
        ]

    return [
        "This dataset passed BIDS structural validation and can serve as input to downstream ClawNeuro BIDS workflows.",
        "Retain the generated report bundle as the provenance record for this validation run.",
    ]


def write_skill_outputs(
    *,
    report_root: Path,
    run_record: Dict[str, Any],
    dataset_summary: Dict[str, Any],
    issue_summary: Dict[str, Any],
    validator_result: Dict[str, Any],
    claw_command: Sequence[str],
    primary_message: str,
    started_at: str,
    completed_at: str,
) -> None:
    validator_path = report_root / VALIDATOR_RELATIVE_PATH
    summary_path = report_root / SUMMARY_RELATIVE_PATH

    validator_artifact = {
        "executable": validator_result.get("executable"),
        "command": validator_result.get("command"),
        "returncode": validator_result.get("returncode"),
        "tool_error": validator_result.get("tool_error"),
        "stderr": validator_result.get("stderr"),
        "stdout": validator_result.get("stdout"),
        "payload": validator_result.get("payload"),
    }
    write_json(summary_path, dataset_summary)
    write_json(validator_path, validator_artifact)
    write_json(report_root / "result.json", run_record)
    write_json(
        report_root / "qc.json",
        {
            "structural_validation": {
                "status": run_record["status"],
                "error_count": issue_summary["error_count"],
                "warning_count": issue_summary["warning_count"],
                "info_count": issue_summary["info_count"],
                "top_issues": issue_summary["top_issues"],
            }
        },
    )
    write_json(
        report_root / "provenance" / "dataset_manifest.json",
        build_dataset_manifest(run_record, dataset_summary),
    )

    validator_command = validator_result.get("command") or []
    write_text(
        report_root / "report.md",
        render_report(
            run_record=run_record,
            dataset_summary=dataset_summary,
            issue_summary=issue_summary,
            primary_message=primary_message,
        ),
    )
    write_text(
        report_root / "reproducibility" / "commands.sh",
        render_commands(claw_command, validator_command),
    )
    write_text(
        report_root / "reproducibility" / "environment.yml",
        render_environment_yaml(validator_result),
    )
    write_text(
        report_root / "reproducibility" / "analysis_log.md",
        render_analysis_log(
            run_record=run_record,
            validator_result=validator_result,
            started_at=started_at,
            completed_at=completed_at,
        ),
    )
    write_checksums(report_root)


def build_dataset_manifest(
    run_record: Dict[str, Any], dataset_summary: Dict[str, Any]
) -> Dict[str, Any]:
    dataset_root = run_record["input"]["dataset_root"]
    dataset_entry = {
        "name": dataset_summary.get("dataset_name") or (Path(dataset_root).name if dataset_root else None),
        "standard": "BIDS",
        "source": "local",
        "kind": "bids-root",
        "path": dataset_root,
        "bids_version": dataset_summary.get("bids_version"),
        "subjects": dataset_summary.get("subjects", []),
        "sessions": dataset_summary.get("sessions", []),
        "tasks": dataset_summary.get("tasks", []),
        "datatypes": dataset_summary.get("datatypes", []),
    }
    return {"datasets": [dataset_entry] if dataset_root else []}


def render_report(
    *,
    run_record: Dict[str, Any],
    dataset_summary: Dict[str, Any],
    issue_summary: Dict[str, Any],
    primary_message: str,
) -> str:
    lines = [
        "# bids-validate report",
        "",
        "## Validation Outcome",
        f"- Status: `{run_record['status']}`",
        f"- Message: {primary_message}",
        f"- Dataset root: `{run_record['input']['dataset_root']}`",
        f"- Structural errors: {issue_summary['error_count']}",
        f"- Structural warnings: {issue_summary['warning_count']}",
        "",
        "## Dataset Summary",
        f"- Dataset name: {dataset_summary.get('dataset_name') or 'unknown'}",
        f"- Declared BIDS version: {dataset_summary.get('bids_version') or 'unknown'}",
        f"- Subjects: {format_list(dataset_summary.get('subjects', []))}",
        f"- Sessions: {format_list(dataset_summary.get('sessions', []))}",
        f"- Tasks: {format_list(dataset_summary.get('tasks', []))}",
        f"- Datatypes: {format_list(dataset_summary.get('datatypes', []))}",
        f"- Modalities: {format_list(dataset_summary.get('modalities', []))}",
        f"- Total files seen by validator: {dataset_summary.get('total_files', 'unknown')}",
        "",
        "## Top Issues",
    ]

    top_issues = issue_summary.get("top_issues", [])
    if top_issues:
        for issue in top_issues:
            label = f"[{issue['severity']}] {issue['code']}"
            if issue.get("subcode"):
                label = f"{label}/{issue['subcode']}"
            location = issue.get("location") or "unknown location"
            message = issue.get("message") or "No upstream message provided."
            lines.append(f"- {label} at `{location}`: {message}")
    else:
        lines.append("- No validator issues were captured.")

    if dataset_summary.get("summary_error"):
        lines.extend(
            [
                "",
                "## Metadata Summary Note",
                f"- {dataset_summary['summary_error']}",
            ]
        )

    lines.extend(["", "## Next Actions"])
    for action in run_record.get("next_actions", []):
        lines.append(f"- {action}")
    lines.append("")
    return "\n".join(lines)


def render_commands(claw_command: Sequence[str], validator_command: Sequence[str]) -> str:
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", "", "# ClawNeuro invocation"]
    lines.append(shell_join(claw_command))
    lines.extend(["", "# Resolved BIDS validator command"])
    lines.append(shell_join(validator_command) if validator_command else "# Validator command unavailable")
    lines.append("")
    return "\n".join(lines)


def render_environment_yaml(validator_result: Dict[str, Any]) -> str:
    lines = [
        "runtime:",
        f"  python_executable: {json.dumps(sys.executable)}",
        f"  python_version: {json.dumps(sys.version.split()[0])}",
        f"  platform: {json.dumps(platform.platform())}",
        "dependencies:",
    ]
    for dependency in ("pybids", "bids-validator-deno", "PyYAML"):
        lines.append(f"  {dependency}: {json.dumps(safe_version(dependency))}")
    lines.extend(
        [
            "validator:",
            f"  executable: {json.dumps(validator_result.get('executable'))}",
            f"  returncode: {json.dumps(validator_result.get('returncode'))}",
        ]
    )
    return "\n".join(lines) + "\n"


def render_analysis_log(
    *,
    run_record: Dict[str, Any],
    validator_result: Dict[str, Any],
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
        f"- Dataset root: {run_record['input']['dataset_root']}",
        f"- Validator executable: {validator_result.get('executable')}",
        f"- Validator return code: {validator_result.get('returncode')}",
    ]
    if validator_result.get("tool_error"):
        lines.append(f"- Tooling note: {validator_result['tool_error']}")
    return "\n".join(lines) + "\n"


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


def empty_dataset_summary(
    input_value: Optional[str],
    dataset_root: Optional[Path],
    dataset_description: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "dataset_root": str(dataset_root) if dataset_root else input_value,
        "dataset_name": dataset_description.get("Name"),
        "bids_version": dataset_description.get("BIDSVersion"),
        "subjects": [],
        "sessions": [],
        "tasks": [],
        "datatypes": [],
        "modalities": [],
        "secondary_modalities": [],
        "total_files": None,
        "size_bytes": None,
    }


def empty_validator_result() -> Dict[str, Any]:
    return {
        "executable": None,
        "command": None,
        "returncode": None,
        "stdout": "",
        "stderr": "",
        "payload": empty_validator_payload(),
        "summary": {},
        "tool_error": None,
    }


def empty_validator_payload() -> Dict[str, Any]:
    return {"issues": {"issues": [], "codeMessages": {}}, "summary": {}}


def format_list(values: Sequence[Any]) -> str:
    if not values:
        return "none"
    return ", ".join(str(value) for value in values)


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def shell_join(parts: Sequence[str]) -> str:
    if not parts:
        return ""
    return " ".join(shlex.quote(str(part)) for part in parts)


def safe_version(distribution_name: str) -> Optional[str]:
    try:
        return importlib_metadata.version(distribution_name)
    except importlib_metadata.PackageNotFoundError:
        return None


def unique_strings(values: Sequence[Any]) -> List[str]:
    seen = []
    seen_set = set()
    for value in values:
        text = str(value)
        if text in seen_set:
            continue
        seen_set.add(text)
        seen.append(text)
    return seen
