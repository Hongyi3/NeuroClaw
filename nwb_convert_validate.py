#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import importlib.metadata as importlib_metadata
import json
from pathlib import Path
import platform
import re
import shlex
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

import yaml

from output_contract import initialize_report_bundle


SUCCESS_EXIT_CODE = 0
VALIDATION_ERROR_EXIT_CODE = 1
TOOLING_ERROR_EXIT_CODE = 2

SUMMARY_RELATIVE_PATH = "tables/nwb_convert_validate_summary.json"
PROVENANCE_RELATIVE_PATH = "provenance/nwb_convert_validate.json"

INPUT_MODE_EXISTING_NWB = "existing_nwb"
INPUT_MODE_SPIKEGLX = "spikeglx"

FAILING_INSPECTOR_IMPORTANCES = {"ERROR", "PYNWB_VALIDATION", "CRITICAL"}

ALLOWED_CONFIG_KEYS = {"source_format", "nwbfile", "subject", "conversion_options"}
ALLOWED_NWBFILE_KEYS = {
    "session_description",
    "identifier",
    "session_start_time",
    "session_id",
    "lab",
    "institution",
}
REQUIRED_NWBFILE_KEYS = {
    "session_description",
    "identifier",
    "session_start_time",
}
ALLOWED_SUBJECT_KEYS = {
    "age",
    "age__reference",
    "description",
    "genotype",
    "sex",
    "species",
    "subject_id",
    "weight",
    "date_of_birth",
    "strain",
}
REQUIRED_SUBJECT_KEYS = {"subject_id", "sex", "species"}
ALLOWED_CONVERSION_OPTION_KEYS = {"streams"}
ALLOWED_SUBJECT_SEX_VALUES = {"M", "F", "U", "O", "XX", "XO"}

SPIKEGLX_PATTERNS = ("*.ap.meta", "*.lf.meta", "*.nidq.meta")
SLUG_PATTERN = re.compile(r"[^A-Za-z0-9]+")

DEMO_REFERENCE = {
    "source": "DANDI",
    "accession": "000623",
    "mode": "documentation-only",
    "note": (
        "Use dandi-fetch after issue 0008 to materialize a published DANDI 000623 NWB asset "
        "locally, then rerun nwb-convert-validate with --input <local-file.nwb>."
    ),
}


def run_from_args(args: Any) -> int:
    if not args.output:
        print(
            "nwb-convert-validate requires --output so ClawNeuro can write the canonical report bundle.",
            file=sys.stderr,
        )
        return TOOLING_ERROR_EXIT_CODE

    report_root = initialize_report_bundle(args.output)
    claw_command = [sys.executable, *sys.argv]
    run_record, exit_code = run_nwb_convert_validate_workflow(
        input_value=args.input,
        report_root=report_root,
        demo_requested=bool(getattr(args, "demo", False)),
        config_value=getattr(args, "config", None),
        claw_command=claw_command,
    )

    print(
        f"nwb-convert-validate completed with status {run_record['status']} "
        f"and wrote {report_root}"
    )
    return exit_code


def run_nwb_convert_validate_workflow(
    *,
    input_value: Optional[str],
    report_root: Path,
    demo_requested: bool,
    config_value: Optional[str],
    claw_command: Sequence[str],
) -> Tuple[Dict[str, Any], int]:
    started_at = now_utc()
    summary = empty_summary(input_value=input_value, config_value=config_value)
    conversion_record = empty_conversion_record()
    warnings: List[str] = []
    tooling_message: Optional[str] = None
    workflow_error: Optional[str] = None

    input_path: Optional[Path] = None
    resolved_nwb_path: Optional[Path] = None
    pynwb_errors: List[Dict[str, Any]] = []
    inspector_messages: List[Dict[str, Any]] = []

    if demo_requested and not input_value:
        tooling_message = (
            "Demo mode for nwb-convert-validate is documentation-only in issue 0007. "
            "Use a published DANDI 000623 NWB asset after issue 0008 materializes it locally, "
            "then rerun with --input <local-file.nwb>."
        )
        summary["demo_reference"] = dict(DEMO_REFERENCE)
    else:
        input_path, input_mode, input_error = inspect_input(input_value=input_value)
        summary["input_mode"] = input_mode
        summary["input_path"] = str(input_path) if input_path else input_value
        tooling_message = input_error

        if tooling_message is None and input_mode == INPUT_MODE_EXISTING_NWB and input_path is not None:
            resolved_nwb_path = input_path
            summary["resolved_nwb_path"] = str(resolved_nwb_path)
            summary["output_nwb_path"] = str(resolved_nwb_path)
            summary["source_format"] = "nwb"
            summary["converted"] = False

        if tooling_message is None and input_mode == INPUT_MODE_SPIKEGLX and input_path is not None:
            config_payload, config_error = load_and_validate_conversion_config(config_value=config_value)
            if config_error:
                tooling_message = config_error
            else:
                summary["source_format"] = "spikeglx"
                summary["config_fields"] = config_field_summary(config_payload)
                destination_path, destination_error = resolve_output_nwb_path(
                    identifier=str(config_payload["nwbfile"]["identifier"]),
                    report_root=report_root,
                )
                summary["output_nwb_path"] = str(destination_path) if destination_path else None
                if destination_error:
                    tooling_message = destination_error
                else:
                    summary["resolved_nwb_path"] = str(destination_path)
                    conversion_record, workflow_error = run_spikeglx_conversion(
                        input_path=input_path,
                        output_nwb_path=destination_path,
                        config_payload=config_payload,
                    )
                    if (
                        workflow_error is not None
                        and conversion_record.get("backend") is None
                        and "not installed" in workflow_error.lower()
                    ):
                        tooling_message = workflow_error
                        workflow_error = None
                    if workflow_error is None:
                        resolved_nwb_path = destination_path
                        summary["converted"] = True
                        summary["streams_requested"] = list(
                            config_payload.get("conversion_options", {}).get("streams", [])
                        )

    if tooling_message is None and workflow_error is None and resolved_nwb_path is not None:
        summary["resolved_nwb_path"] = str(resolved_nwb_path)
        if resolved_nwb_path.exists():
            summary["output_file_size_bytes"] = resolved_nwb_path.stat().st_size
        else:
            workflow_error = (
                f"NWB output path {resolved_nwb_path} was expected but no file was written."
            )

    if tooling_message is None and workflow_error is None and resolved_nwb_path is not None:
        pynwb_errors, pynwb_tool_error = run_pynwb_validation(resolved_nwb_path)
        if pynwb_tool_error:
            tooling_message = pynwb_tool_error

    if tooling_message is None and workflow_error is None and resolved_nwb_path is not None:
        inspector_messages, inspector_tool_error = run_nwb_inspector(resolved_nwb_path)
        if inspector_tool_error:
            tooling_message = inspector_tool_error

    inspector_counts = summarize_inspector_messages(inspector_messages)
    summary["pynwb_error_count"] = len(pynwb_errors)
    summary["inspector_message_count"] = len(inspector_messages)
    summary["inspector_counts"] = inspector_counts
    summary["inspector_failure_count"] = sum(
        inspector_counts.get(key, 0)
        for key in ("error", "pynwb_validation", "critical")
    )
    summary["highest_inspector_importance"] = highest_importance(inspector_messages)
    summary["top_findings"] = build_top_findings(
        pynwb_errors=pynwb_errors,
        inspector_messages=inspector_messages,
    )

    status, exit_code, primary_message = determine_status(
        tooling_message=tooling_message,
        workflow_error=workflow_error,
        pynwb_errors=pynwb_errors,
        inspector_messages=inspector_messages,
    )
    next_actions = build_next_actions(
        status=status,
        summary=summary,
        tooling_message=tooling_message,
        workflow_error=workflow_error,
        pynwb_errors=pynwb_errors,
        inspector_messages=inspector_messages,
    )

    completed_at = now_utc()
    run_record = {
        "skill": "nwb-convert-validate",
        "status": status,
        "message": primary_message,
        "input": {
            "raw": input_value,
            "input_mode": summary.get("input_mode"),
            "input_path": summary.get("input_path"),
            "config_path": summary.get("config_path"),
            "resolved_nwb_path": summary.get("resolved_nwb_path"),
            "demo_requested": demo_requested,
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
        conversion_record=conversion_record,
        pynwb_errors=pynwb_errors,
        inspector_messages=inspector_messages,
        warnings=warnings,
        claw_command=claw_command,
        primary_message=primary_message,
        started_at=started_at,
        completed_at=completed_at,
    )
    return run_record, exit_code


def inspect_input(input_value: Optional[str]) -> Tuple[Optional[Path], Optional[str], Optional[str]]:
    if not input_value:
        return (
            None,
            None,
            (
                "nwb-convert-validate requires either a local `.nwb` file or a local SpikeGLX folder "
                "via --input."
            ),
        )

    input_path = Path(input_value).expanduser()
    if not input_path.exists():
        return None, None, f"Input {input_value!r} was not found."

    input_path = input_path.resolve()
    if input_path.is_file():
        if input_path.suffix.lower() == ".nwb":
            return input_path, INPUT_MODE_EXISTING_NWB, None
        return (
            None,
            None,
            (
                f"Input {input_path!s} is a file, but only existing `.nwb` files are supported. "
                "Other raw formats are not supported in issue 0007."
            ),
        )

    if input_path.is_dir():
        if looks_like_spikeglx_folder(input_path):
            return input_path, INPUT_MODE_SPIKEGLX, None
        return (
            None,
            None,
            (
                f"Input {input_path!s} is a directory, but it does not match the reviewed SpikeGLX "
                "folder signatures for issue 0007."
            ),
        )

    return None, None, f"Input {input_path!s} is neither a file nor a directory."


def looks_like_spikeglx_folder(folder_path: Path) -> bool:
    return any(any(folder_path.rglob(pattern)) for pattern in SPIKEGLX_PATTERNS)


def load_and_validate_conversion_config(
    *, config_value: Optional[str]
) -> Tuple[Dict[str, Any], Optional[str]]:
    if not config_value:
        return {}, (
            "SpikeGLX conversion mode requires --config pointing to a curated YAML or JSON file."
        )

    config_path = Path(config_value).expanduser()
    if not config_path.exists():
        return {}, f"Conversion config {config_value!r} was not found."
    if not config_path.is_file():
        return {}, f"Conversion config {config_path!s} must be a file."

    try:
        payload = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return {}, f"Unable to parse conversion config {config_path!s}: {exc}"

    if not isinstance(payload, dict):
        return {}, "Conversion config must contain a top-level mapping."

    normalized_payload, error = validate_conversion_config(
        payload=payload,
        config_path=config_path.resolve(),
    )
    return normalized_payload, error


def validate_conversion_config(
    *, payload: Dict[str, Any], config_path: Path
) -> Tuple[Dict[str, Any], Optional[str]]:
    unexpected_keys = sorted(set(payload) - ALLOWED_CONFIG_KEYS)
    if unexpected_keys:
        return {}, (
            "Conversion config contains unsupported top-level keys: "
            f"{', '.join(unexpected_keys)}."
        )

    source_format = payload.get("source_format")
    if source_format != "spikeglx":
        return {}, "Conversion config `source_format` must be exactly `spikeglx`."

    nwbfile = payload.get("nwbfile")
    if not isinstance(nwbfile, dict):
        return {}, "Conversion config must contain an `nwbfile` mapping."

    unexpected_nwbfile_keys = sorted(set(nwbfile) - ALLOWED_NWBFILE_KEYS)
    if unexpected_nwbfile_keys:
        return {}, (
            "Conversion config `nwbfile` contains unsupported keys: "
            f"{', '.join(unexpected_nwbfile_keys)}."
        )

    missing_nwbfile_keys = sorted(key for key in REQUIRED_NWBFILE_KEYS if not nwbfile.get(key))
    if missing_nwbfile_keys:
        return {}, (
            "Conversion config `nwbfile` is missing required keys: "
            f"{', '.join(missing_nwbfile_keys)}."
        )

    normalized_nwbfile: Dict[str, Any] = {}
    for key in sorted(nwbfile):
        value = nwbfile[key]
        if not isinstance(value, str) or not value.strip():
            return {}, f"Conversion config `nwbfile.{key}` must be a non-empty string."
        normalized_nwbfile[key] = value.strip()

    normalized_nwbfile["session_start_time"], time_error = normalize_datetime_string(
        normalized_nwbfile["session_start_time"],
        field_name="nwbfile.session_start_time",
    )
    if time_error:
        return {}, time_error

    normalized_subject: Optional[Dict[str, Any]] = None
    if "subject" in payload:
        subject = payload.get("subject")
        if not isinstance(subject, dict):
            return {}, "Conversion config `subject` must be a mapping when provided."
        unexpected_subject_keys = sorted(set(subject) - ALLOWED_SUBJECT_KEYS)
        if unexpected_subject_keys:
            return {}, (
                "Conversion config `subject` contains unsupported keys: "
                f"{', '.join(unexpected_subject_keys)}."
            )
        missing_subject_keys = sorted(key for key in REQUIRED_SUBJECT_KEYS if not subject.get(key))
        if missing_subject_keys:
            return {}, (
                "Conversion config `subject` is missing required keys: "
                f"{', '.join(missing_subject_keys)}."
            )
        normalized_subject = {}
        for key in sorted(subject):
            value = subject[key]
            if not isinstance(value, str) or not value.strip():
                return {}, f"Conversion config `subject.{key}` must be a non-empty string."
            normalized_subject[key] = value.strip()
        if normalized_subject.get("sex") not in ALLOWED_SUBJECT_SEX_VALUES:
            return {}, (
                "Conversion config `subject.sex` must be one of "
                f"{', '.join(sorted(ALLOWED_SUBJECT_SEX_VALUES))}."
            )
        if "date_of_birth" in normalized_subject:
            normalized_subject["date_of_birth"], time_error = normalize_datetime_string(
                normalized_subject["date_of_birth"],
                field_name="subject.date_of_birth",
            )
            if time_error:
                return {}, time_error

    normalized_conversion_options: Dict[str, Any] = {}
    if "conversion_options" in payload:
        conversion_options = payload.get("conversion_options")
        if not isinstance(conversion_options, dict):
            return {}, "Conversion config `conversion_options` must be a mapping when provided."
        unexpected_conversion_keys = sorted(
            set(conversion_options) - ALLOWED_CONVERSION_OPTION_KEYS
        )
        if unexpected_conversion_keys:
            return {}, (
                "Conversion config `conversion_options` contains unsupported keys: "
                f"{', '.join(unexpected_conversion_keys)}."
            )
        if "streams" in conversion_options:
            streams = conversion_options["streams"]
            if not isinstance(streams, list) or not streams:
                return {}, (
                    "Conversion config `conversion_options.streams` must be a non-empty list of strings."
                )
            normalized_streams = []
            for item in streams:
                if not isinstance(item, str) or not item.strip():
                    return {}, (
                        "Conversion config `conversion_options.streams` must contain non-empty strings."
                    )
                normalized_streams.append(item.strip())
            normalized_conversion_options["streams"] = normalized_streams

    normalized_payload = {
        "config_path": str(config_path),
        "source_format": "spikeglx",
        "nwbfile": normalized_nwbfile,
        "conversion_options": normalized_conversion_options,
    }
    if normalized_subject is not None:
        normalized_payload["subject"] = normalized_subject

    return normalized_payload, None


def normalize_datetime_string(value: str, *, field_name: str) -> Tuple[str, Optional[str]]:
    candidate = value.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError as exc:
        return "", f"Conversion config `{field_name}` must be an ISO 8601 datetime: {exc}"

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return "", (
            f"Conversion config `{field_name}` must be timezone-aware, for example "
            "`2024-01-01T12:00:00+00:00`."
        )
    return parsed.isoformat(), None


def config_field_summary(config_payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "config_path": config_payload.get("config_path"),
        "nwbfile_fields": sorted(config_payload.get("nwbfile", {}).keys()),
        "subject_fields": sorted(config_payload.get("subject", {}).keys()),
        "conversion_option_fields": sorted(config_payload.get("conversion_options", {}).keys()),
    }


def resolve_output_nwb_path(
    *, identifier: str, report_root: Path
) -> Tuple[Optional[Path], Optional[str]]:
    destination_root = report_root.resolve().parent / "nwb"
    if destination_root.exists() and destination_root.is_file():
        return None, f"Destination root {destination_root!s} is a file."

    destination_root.mkdir(parents=True, exist_ok=True)
    output_path = destination_root / f"{slugify(identifier)}.nwb"
    if output_path.exists():
        return (
            None,
            (
                f"Deterministic NWB output path {output_path!s} already exists. "
                "Remove it or choose a different identifier in the conversion config."
            ),
        )
    return output_path.resolve(), None


def slugify(value: str) -> str:
    cleaned = SLUG_PATTERN.sub("-", value.strip().lower()).strip("-")
    return cleaned or "converted-nwb"


def run_spikeglx_conversion(
    *,
    input_path: Path,
    output_nwb_path: Path,
    config_payload: Dict[str, Any],
) -> Tuple[Dict[str, Any], Optional[str]]:
    converter_class, load_error = load_spikeglx_converter()
    if load_error:
        return empty_conversion_record(), load_error

    streams = list(config_payload.get("conversion_options", {}).get("streams", []))
    init_kwargs: Dict[str, Any] = {"folder_path": str(input_path)}
    if streams:
        init_kwargs["streams"] = streams

    metadata: Dict[str, Any] = {}
    try:
        converter = converter_class(**init_kwargs)
        if hasattr(converter, "get_metadata"):
            metadata = deep_update({}, converter.get_metadata())
        metadata = deep_update(metadata, {"NWBFile": dict(config_payload["nwbfile"])})
        if "subject" in config_payload:
            metadata = deep_update(metadata, {"Subject": dict(config_payload["subject"])})
        converter.run_conversion(
            nwbfile_path=str(output_nwb_path),
            metadata=metadata,
            overwrite=False,
            conversion_options={},
        )
    except Exception as exc:  # pragma: no cover - exercised via monkeypatched failures
        return empty_conversion_record(), (
            "SpikeGLX to NWB conversion failed through NeuroConv: "
            f"{exc}"
        )

    return {
        "backend": "neuroconv.SpikeGLXConverterPipe",
        "source_format": "spikeglx",
        "input_path": str(input_path),
        "output_nwb_path": str(output_nwb_path),
        "parameters": {
            "streams_requested": streams,
            "metadata_fields_provided": {
                "nwbfile": sorted(config_payload.get("nwbfile", {}).keys()),
                "subject": sorted(config_payload.get("subject", {}).keys()),
            },
        },
    }, None


def load_spikeglx_converter() -> Tuple[Optional[Any], Optional[str]]:
    try:
        from neuroconv.converters import SpikeGLXConverterPipe
    except ImportError:
        return None, (
            "NeuroConv with SpikeGLX support is not installed. Install the core dependency "
            "`neuroconv[spikeglx]` to use raw SpikeGLX conversion mode."
        )
    return SpikeGLXConverterPipe, None


def run_pynwb_validation(nwb_path: Path) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    try:
        from pynwb import validate
    except ImportError:
        return [], "PyNWB is not installed. Install the core dependency `pynwb`."

    try:
        errors = validate(paths=[str(nwb_path)])
    except Exception as exc:  # pragma: no cover - defensive against upstream runtime failures
        return [], f"PyNWB validation failed unexpectedly for {nwb_path!s}: {exc}"

    normalized_errors = []
    for error in errors:
        if isinstance(error, dict):
            normalized_errors.append(
                {
                    "name": error.get("name"),
                    "reason": error.get("reason"),
                    "location": error.get("location"),
                }
            )
            continue
        normalized_errors.append(
            {
                "name": getattr(error, "name", type(error).__name__),
                "reason": getattr(error, "reason", str(error)),
                "location": getattr(error, "location", None),
            }
        )
    return normalized_errors, None


def run_nwb_inspector(nwb_path: Path) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    try:
        from nwbinspector import inspect_nwbfile
    except ImportError:
        return [], "NWB Inspector is not installed. Install the core dependency `nwbinspector`."

    try:
        messages = list(inspect_nwbfile(nwb_path, skip_validate=True))
    except Exception as exc:  # pragma: no cover - defensive against upstream runtime failures
        return [], f"NWB Inspector failed unexpectedly for {nwb_path!s}: {exc}"

    normalized_messages = []
    for message in messages:
        if message is None:
            continue
        if isinstance(message, dict):
            normalized_messages.append(
                {
                    "message": message.get("message"),
                    "importance": str(message.get("importance")),
                    "severity": str(message.get("severity")),
                    "check_function_name": message.get("check_function_name"),
                    "object_type": message.get("object_type"),
                    "object_name": message.get("object_name"),
                    "location": message.get("location"),
                    "file_path": message.get("file_path"),
                }
            )
            continue
        normalized_messages.append(
            {
                "message": getattr(message, "message", str(message)),
                "importance": getattr(getattr(message, "importance", None), "name", None),
                "severity": getattr(getattr(message, "severity", None), "name", None),
                "check_function_name": getattr(message, "check_function_name", None),
                "object_type": getattr(message, "object_type", None),
                "object_name": getattr(message, "object_name", None),
                "location": getattr(message, "location", None),
                "file_path": getattr(message, "file_path", None),
            }
        )
    return normalized_messages, None


def summarize_inspector_messages(messages: Sequence[Dict[str, Any]]) -> Dict[str, int]:
    counts = {
        "best_practice_suggestion": 0,
        "best_practice_violation": 0,
        "critical": 0,
        "pynwb_validation": 0,
        "error": 0,
        "unknown": 0,
    }
    for message in messages:
        importance = normalize_importance_name(message.get("importance"))
        counts[importance] = counts.get(importance, 0) + 1
    return counts


def highest_importance(messages: Sequence[Dict[str, Any]]) -> Optional[str]:
    priority = [
        "ERROR",
        "PYNWB_VALIDATION",
        "CRITICAL",
        "BEST_PRACTICE_VIOLATION",
        "BEST_PRACTICE_SUGGESTION",
    ]
    seen = {str(message.get("importance")) for message in messages if message.get("importance")}
    for label in priority:
        if label in seen:
            return label
    return None


def build_top_findings(
    *,
    pynwb_errors: Sequence[Dict[str, Any]],
    inspector_messages: Sequence[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    for error in pynwb_errors[:5]:
        findings.append(
            {
                "source": "pynwb",
                "label": str(error.get("name") or "PyNWB error"),
                "message": str(error.get("reason") or "No PyNWB error message provided."),
                "location": error.get("location"),
            }
        )
    for message in inspector_messages[:5]:
        findings.append(
            {
                "source": "nwbinspector",
                "label": str(message.get("importance") or "UNKNOWN"),
                "message": str(message.get("message") or "No NWB Inspector message provided."),
                "location": message.get("location"),
                "check_function_name": message.get("check_function_name"),
            }
        )
    return findings


def determine_status(
    *,
    tooling_message: Optional[str],
    workflow_error: Optional[str],
    pynwb_errors: Sequence[Dict[str, Any]],
    inspector_messages: Sequence[Dict[str, Any]],
) -> Tuple[str, int, str]:
    if tooling_message:
        return "tooling_error", TOOLING_ERROR_EXIT_CODE, tooling_message

    if workflow_error:
        return "failed", VALIDATION_ERROR_EXIT_CODE, workflow_error

    if pynwb_errors:
        return (
            "failed",
            VALIDATION_ERROR_EXIT_CODE,
            f"PyNWB schema validation reported {len(pynwb_errors)} error(s).",
        )

    failing_inspector_messages = [
        message
        for message in inspector_messages
        if str(message.get("importance")) in FAILING_INSPECTOR_IMPORTANCES
    ]
    if failing_inspector_messages:
        return (
            "failed",
            VALIDATION_ERROR_EXIT_CODE,
            f"NWB Inspector reported {len(failing_inspector_messages)} failure-level finding(s).",
        )

    if inspector_messages:
        return (
            "passed_with_warnings",
            SUCCESS_EXIT_CODE,
            f"NWB file passed schema validation with {len(inspector_messages)} best-practice finding(s).",
        )

    return (
        "passed",
        SUCCESS_EXIT_CODE,
        "NWB file passed PyNWB schema validation and NWB Inspector best-practice inspection.",
    )


def build_next_actions(
    *,
    status: str,
    summary: Dict[str, Any],
    tooling_message: Optional[str],
    workflow_error: Optional[str],
    pynwb_errors: Sequence[Dict[str, Any]],
    inspector_messages: Sequence[Dict[str, Any]],
) -> List[str]:
    if status == "tooling_error":
        actions = [tooling_message or "Resolve the reported tooling/input problem and rerun."]
        if summary.get("demo_reference"):
            actions.append(
                "After dandi-fetch is implemented, materialize the referenced public NWB asset locally and rerun with --input <local-file.nwb>."
            )
        return actions

    if status == "failed":
        actions = []
        if workflow_error:
            actions.append(workflow_error)
        if pynwb_errors:
            actions.append(
                "Fix the PyNWB schema errors recorded in tables/nwb_convert_validate_summary.json before downstream analysis."
            )
        if inspector_messages:
            actions.append(
                "Review the failure-level NWB Inspector findings and correct the source metadata or conversion inputs."
            )
        return actions or ["Review the report bundle and rerun after correcting the failure."]

    if status == "passed_with_warnings":
        return [
            "Review the NWB Inspector best-practice findings before calling this file analysis-ready.",
            "Retain the report bundle as the provenance record for this NWB validation run.",
        ]

    return [
        "Use the validated NWB file as input to downstream NWB-native skills such as spike-pipeline.",
        "Retain the report bundle as the provenance record for this NWB validation run.",
    ]


def write_skill_outputs(
    *,
    report_root: Path,
    run_record: Dict[str, Any],
    summary: Dict[str, Any],
    conversion_record: Dict[str, Any],
    pynwb_errors: Sequence[Dict[str, Any]],
    inspector_messages: Sequence[Dict[str, Any]],
    warnings: Sequence[str],
    claw_command: Sequence[str],
    primary_message: str,
    started_at: str,
    completed_at: str,
) -> None:
    summary_path = report_root / SUMMARY_RELATIVE_PATH
    provenance_path = report_root / PROVENANCE_RELATIVE_PATH

    write_json(summary_path, summary)
    write_json(
        provenance_path,
        {
            "skill": "nwb-convert-validate",
            "status": run_record["status"],
            "message": primary_message,
            "started_at_utc": started_at,
            "completed_at_utc": completed_at,
            "tools": {
                "pynwb": safe_version("pynwb"),
                "nwbinspector": safe_version("nwbinspector"),
                "neuroconv": safe_version("neuroconv"),
            },
            "conversion": conversion_record,
            "pynwb_validation": {
                "error_count": len(pynwb_errors),
                "errors": list(pynwb_errors),
            },
            "nwb_inspector": {
                "message_count": len(inspector_messages),
                "messages": list(inspector_messages),
                "skip_validate": True,
            },
            "summary": summary,
            "warnings": list(warnings),
        },
    )
    write_json(report_root / "result.json", run_record)
    write_json(
        report_root / "qc.json",
        {
            "nwb_validation": {
                "status": run_record["status"],
                "input_mode": summary.get("input_mode"),
                "pynwb_error_count": summary.get("pynwb_error_count"),
                "inspector_message_count": summary.get("inspector_message_count"),
                "inspector_failure_count": summary.get("inspector_failure_count"),
                "inspector_counts": summary.get("inspector_counts", {}),
                "top_findings": summary.get("top_findings", []),
            }
        },
    )
    write_json(
        report_root / "provenance" / "dataset_manifest.json",
        build_dataset_manifest(summary=summary, conversion_record=conversion_record),
    )
    write_text(
        report_root / "report.md",
        render_report(
            run_record=run_record,
            summary=summary,
            primary_message=primary_message,
        ),
    )
    write_text(
        report_root / "reproducibility" / "commands.sh",
        render_commands(
            claw_command=claw_command,
            summary=summary,
            conversion_record=conversion_record,
        ),
    )
    write_text(
        report_root / "reproducibility" / "environment.yml",
        render_environment_yaml(),
    )
    write_text(
        report_root / "reproducibility" / "analysis_log.md",
        render_analysis_log(
            run_record=run_record,
            summary=summary,
            started_at=started_at,
            completed_at=completed_at,
        ),
    )
    write_checksums(report_root)


def build_dataset_manifest(
    *, summary: Dict[str, Any], conversion_record: Dict[str, Any]
) -> Dict[str, Any]:
    datasets = []
    input_path = summary.get("input_path")
    input_mode = summary.get("input_mode")
    resolved_nwb_path = summary.get("resolved_nwb_path")

    if input_mode == INPUT_MODE_EXISTING_NWB and input_path:
        datasets.append(
            {
                "name": Path(input_path).name,
                "standard": "NWB",
                "source": "local",
                "kind": "nwb-file",
                "role": "input",
                "path": input_path,
            }
        )

    if input_mode == INPUT_MODE_SPIKEGLX and input_path:
        datasets.append(
            {
                "name": Path(input_path).name,
                "standard": "SpikeGLX",
                "source": "local",
                "kind": "spikeglx-folder",
                "role": "input",
                "path": input_path,
                "streams_requested": conversion_record.get("parameters", {}).get(
                    "streams_requested", []
                ),
            }
        )

    if resolved_nwb_path and Path(resolved_nwb_path).exists():
        datasets.append(
            {
                "name": Path(resolved_nwb_path).name,
                "standard": "NWB",
                "source": "local",
                "kind": "nwb-file",
                "role": "output" if summary.get("converted") else "validated-input",
                "path": resolved_nwb_path,
                "derived_from": input_path if summary.get("converted") else None,
            }
        )

    return {"datasets": datasets}


def render_report(
    *,
    run_record: Dict[str, Any],
    summary: Dict[str, Any],
    primary_message: str,
) -> str:
    lines = [
        "# nwb-convert-validate report",
        "",
        "## Workflow Outcome",
        f"- Status: `{run_record['status']}`",
        f"- Message: {primary_message}",
        f"- Input mode: `{summary.get('input_mode') or 'documentation-only-demo'}`",
        f"- Input path: `{summary.get('input_path') or 'not provided'}`",
        f"- Resolved NWB path: `{summary.get('resolved_nwb_path') or 'not generated'}`",
        f"- Config path: `{summary.get('config_path') or 'not used'}`",
        "",
        "## Conversion Summary",
        f"- Source format: `{summary.get('source_format') or 'not detected'}`",
        f"- Converted during this run: `{summary.get('converted')}`",
        f"- Deterministic output path: `{summary.get('output_nwb_path') or 'not applicable'}`",
        f"- Streams requested: {format_list(summary.get('streams_requested', []))}",
        "",
        "## Validation Summary",
        f"- PyNWB schema errors: {summary.get('pynwb_error_count', 0)}",
        f"- NWB Inspector messages: {summary.get('inspector_message_count', 0)}",
        f"- NWB Inspector failure-level findings: {summary.get('inspector_failure_count', 0)}",
        f"- Highest inspector importance: {summary.get('highest_inspector_importance') or 'none'}",
        "",
        "## Top Findings",
    ]

    top_findings = summary.get("top_findings", [])
    if top_findings:
        for finding in top_findings:
            location = finding.get("location") or "unknown location"
            label = finding.get("label") or finding.get("source") or "finding"
            message = finding.get("message") or "No message provided."
            lines.append(f"- [{finding.get('source', 'unknown')}] {label} at `{location}`: {message}")
    else:
        lines.append("- No schema or best-practice findings were recorded.")

    if summary.get("demo_reference"):
        demo_reference = summary["demo_reference"]
        lines.extend(
            [
                "",
                "## Demo Reference",
                f"- Source: {demo_reference.get('source')}",
                f"- Accession: {demo_reference.get('accession')}",
                f"- Note: {demo_reference.get('note')}",
            ]
        )

    lines.extend(["", "## Next Actions"])
    for action in run_record.get("next_actions", []):
        lines.append(f"- {action}")
    lines.append("")
    return "\n".join(lines)


def render_commands(
    *,
    claw_command: Sequence[str],
    summary: Dict[str, Any],
    conversion_record: Dict[str, Any],
) -> str:
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", "", "# ClawNeuro invocation"]
    lines.append(shell_join(claw_command))
    lines.extend(["", "# Internal validation calls"])
    resolved_nwb_path = summary.get("resolved_nwb_path")
    if resolved_nwb_path:
        lines.append(f"# pynwb.validate(paths=[{json.dumps(resolved_nwb_path)}])")
        lines.append(
            "# nwbinspector.inspect_nwbfile("
            f"{json.dumps(resolved_nwb_path)}, skip_validate=True)"
        )
    else:
        lines.append("# No NWB validation call was executed.")
    lines.extend(["", "# Internal conversion call summary"])
    if conversion_record.get("backend"):
        lines.append(
            "# SpikeGLXConverterPipe("
            f"folder_path={json.dumps(conversion_record.get('input_path'))}, "
            f"streams={json.dumps(conversion_record.get('parameters', {}).get('streams_requested', []))}"
            ").run_conversion("
            f"nwbfile_path={json.dumps(conversion_record.get('output_nwb_path'))}, "
            "metadata=<curated>, "
            "overwrite=False, "
            "conversion_options={})"
        )
    else:
        lines.append("# No conversion call was executed.")
    lines.append("")
    return "\n".join(lines)


def render_environment_yaml() -> str:
    lines = [
        "runtime:",
        f"  python_executable: {json.dumps(sys.executable)}",
        f"  python_version: {json.dumps(sys.version.split()[0])}",
        f"  platform: {json.dumps(platform.platform())}",
        "dependencies:",
    ]
    for dependency in ("pynwb", "nwbinspector", "neuroconv", "PyYAML"):
        lines.append(f"  {dependency.replace('-', '_')}: {json.dumps(safe_version(dependency))}")
    return "\n".join(lines) + "\n"


def render_analysis_log(
    *,
    run_record: Dict[str, Any],
    summary: Dict[str, Any],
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
        f"- Input mode: {summary.get('input_mode') or 'documentation-only-demo'}",
        f"- Input path: {summary.get('input_path') or 'not provided'}",
        f"- Config path: {summary.get('config_path') or 'not used'}",
        f"- Resolved NWB path: {summary.get('resolved_nwb_path') or 'not generated'}",
        f"- PyNWB errors: {summary.get('pynwb_error_count', 0)}",
        f"- NWB Inspector messages: {summary.get('inspector_message_count', 0)}",
        f"- Highest inspector importance: {summary.get('highest_inspector_importance') or 'none'}",
    ]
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


def empty_summary(input_value: Optional[str], config_value: Optional[str]) -> Dict[str, Any]:
    return {
        "input_mode": None,
        "input_path": input_value,
        "config_path": str(Path(config_value).expanduser().resolve()) if config_value else None,
        "source_format": None,
        "converted": False,
        "output_nwb_path": None,
        "resolved_nwb_path": None,
        "streams_requested": [],
        "output_file_size_bytes": None,
        "pynwb_error_count": 0,
        "inspector_message_count": 0,
        "inspector_failure_count": 0,
        "inspector_counts": {},
        "highest_inspector_importance": None,
        "top_findings": [],
        "config_fields": {
            "config_path": str(Path(config_value).expanduser().resolve()) if config_value else None,
            "nwbfile_fields": [],
            "subject_fields": [],
            "conversion_option_fields": [],
        },
        "demo_reference": None,
    }


def empty_conversion_record() -> Dict[str, Any]:
    return {
        "backend": None,
        "source_format": None,
        "input_path": None,
        "output_nwb_path": None,
        "parameters": {
            "streams_requested": [],
            "metadata_fields_provided": {"nwbfile": [], "subject": []},
        },
    }


def deep_update(base: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
    merged = dict(base)
    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_update(merged[key], value)
        else:
            merged[key] = value
    return merged


def normalize_importance_name(value: Optional[str]) -> str:
    if not value:
        return "unknown"
    return str(value).lower()


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def safe_version(distribution: str) -> Optional[str]:
    try:
        return importlib_metadata.version(distribution)
    except importlib_metadata.PackageNotFoundError:
        return None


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
