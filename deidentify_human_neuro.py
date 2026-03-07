#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import importlib
import importlib.metadata as importlib_metadata
import json
from pathlib import Path
import platform
import re
import shlex
from io import StringIO
from contextlib import redirect_stderr, redirect_stdout
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from output_contract import initialize_report_bundle


SUCCESS_EXIT_CODE = 0
DEIDENTIFY_ERROR_EXIT_CODE = 1
TOOLING_ERROR_EXIT_CODE = 2

SUMMARY_RELATIVE_PATH = "tables/deidentify_summary.json"
PROVENANCE_RELATIVE_PATH = "provenance/deidentify_human_neuro.json"

SUPPORTED_DATATYPES = ("meg", "eeg", "ieeg", "anat")
ANATOMICAL_SUFFIXES = ("T1w", "FLASH")
LANDMARK_KEY_PREFIX = "AnatomicalLandmarkCoordinates"
SUBJECT_LABEL_PATTERN = re.compile(r"\bsub-[A-Za-z0-9]+\b")


def run_from_args(args: Any) -> int:
    if not args.output:
        print(
            "deidentify-human-neuro requires --output so ClawNeuro can write the canonical report bundle.",
            file=sys.stderr,
        )
        return TOOLING_ERROR_EXIT_CODE

    report_root = initialize_report_bundle(args.output)
    claw_command = [sys.executable, *sys.argv]
    run_record, exit_code = run_deidentify_workflow(
        input_value=args.input,
        report_root=report_root,
        demo_requested=bool(getattr(args, "demo", False)),
        destination_value=getattr(args, "destination", None),
        claw_command=claw_command,
    )

    print(
        f"deidentify-human-neuro completed with status {run_record['status']} "
        f"and wrote {report_root}"
    )
    return exit_code


def run_deidentify_workflow(
    *,
    input_value: Optional[str],
    report_root: Path,
    demo_requested: bool,
    destination_value: Optional[str],
    claw_command: Sequence[str],
) -> Tuple[Dict[str, Any], int]:
    started_at = now_utc()
    dataset_root, dataset_description, input_error = inspect_input(input_value, demo_requested)
    summary = empty_summary(input_value, dataset_root, dataset_description)
    warnings: List[str] = []
    preflight_error: Optional[str] = None
    destination_root: Optional[Path] = None
    destination_error: Optional[str] = None
    operation_record = empty_operation_record()
    tooling_message: Optional[str] = None

    internal_context: Dict[str, Any] = {
        "subject_ids": [],
        "supported_datatypes": [],
        "unsupported_datatypes": [],
    }

    if input_error is None and dataset_root is not None:
        summary, warnings, preflight_error, internal_context = inspect_dataset(
            dataset_root=dataset_root,
            dataset_description=dataset_description,
        )

    if (
        input_error is None
        and preflight_error is None
        and dataset_root is not None
    ):
        destination_root, destination_error = resolve_destination(
            dataset_root=dataset_root,
            dataset_name=summary["dataset_name"],
            report_root=report_root,
            destination_value=destination_value,
        )
        summary["destination_root"] = str(destination_root) if destination_root else None

    if (
        input_error is None
        and preflight_error is None
        and destination_error is None
        and dataset_root is not None
        and destination_root is not None
    ):
        mne_bids_module, import_error = load_mne_bids_module()
        if import_error:
            tooling_message = import_error
        else:
            subject_mapping = build_subject_mapping(internal_context["subject_ids"])
            operation_record, workflow_error = anonymize_dataset(
                mne_bids_module=mne_bids_module,
                dataset_root=dataset_root,
                destination_root=destination_root,
                datatypes=internal_context["supported_datatypes"],
                subject_mapping=subject_mapping,
            )
            if workflow_error:
                preflight_error = workflow_error
            elif not destination_root.exists():
                preflight_error = (
                    "MNE-BIDS reported success but did not create the requested de-identified dataset copy."
                )

    status, exit_code, primary_message = determine_status(
        input_error=input_error,
        destination_error=destination_error,
        preflight_error=preflight_error,
        tooling_message=tooling_message,
        warnings=warnings,
    )
    next_actions = build_next_actions(
        status=status,
        primary_message=primary_message,
        summary=summary,
        warnings=warnings,
    )

    completed_at = now_utc()
    run_record = {
        "skill": "deidentify-human-neuro",
        "status": status,
        "message": primary_message,
        "input": {
            "raw": input_value,
            "dataset_root": str(dataset_root) if dataset_root else None,
            "destination_root": str(destination_root) if destination_root else None,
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
        warnings=warnings,
        operation_record=operation_record,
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
                "Demo mode for deidentify-human-neuro is documentation-only in issue 0006. "
                "Prepare a local public BIDS example and rerun with --input <local-bids-root>."
            ),
        )

    if not input_value:
        return (
            None,
            {},
            (
                "deidentify-human-neuro currently accepts only a local BIDS root via --input. "
                "Fetch public accessions locally first and rerun on the materialized dataset root."
            ),
        )

    dataset_root = Path(input_value).expanduser()
    if not dataset_root.exists():
        return (
            None,
            {},
            (
                f"Input {input_value!r} was not found. deidentify-human-neuro currently accepts "
                "only an existing local BIDS root."
            ),
        )

    if not dataset_root.is_dir():
        return (
            None,
            {},
            (
                f"Input {str(dataset_root)!r} is not a directory. deidentify-human-neuro expects "
                "a BIDS root directory."
            ),
        )

    dataset_description_path = dataset_root / "dataset_description.json"
    if not dataset_description_path.exists():
        return (
            dataset_root.resolve(),
            {},
            (
                f"{dataset_root} is missing dataset_description.json and does not look like a BIDS root. "
                "Point deidentify-human-neuro at the dataset root directory."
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


def inspect_dataset(
    *, dataset_root: Path, dataset_description: Dict[str, Any]
) -> Tuple[Dict[str, Any], List[str], Optional[str], Dict[str, Any]]:
    subject_ids = collect_subject_ids(dataset_root)
    human_subject_ids = [subject_id for subject_id in subject_ids if subject_id != "emptyroom"]
    datatypes = collect_datatypes(dataset_root)
    supported_datatypes = sorted(dtype for dtype in datatypes if dtype in SUPPORTED_DATATYPES)
    unsupported_datatypes = sorted(dtype for dtype in datatypes if dtype not in SUPPORTED_DATATYPES)
    anatomical_images = collect_anatomical_images(dataset_root)
    anatomical_landmark_ready_count = 0
    anatomical_missing_landmarks_count = 0
    anatomical_sidecar_count = 0
    warnings: List[str] = []
    failure_reasons: List[str] = []

    if not human_subject_ids:
        failure_reasons.append(
            "No human BIDS subject directories were found. This skill expects at least one `sub-*` human subject."
        )

    if not datatypes:
        failure_reasons.append(
            "No BIDS datatype directories were detected under subject/session folders."
        )

    if unsupported_datatypes:
        failure_reasons.append(
            "This implementation supports only `meg`, `eeg`, `ieeg`, and landmark-ready `anat` datatypes. "
            f"Found unsupported datatypes: {', '.join(unsupported_datatypes)}."
        )

    if "anat" in supported_datatypes:
        if not anatomical_images:
            failure_reasons.append(
                "BIDS datatype `anat` is present, but no supported T1w or FLASH anatomical images were found."
            )
        for image_path in anatomical_images:
            sidecar_path = anatomical_sidecar_path(image_path)
            if sidecar_path.exists():
                anatomical_sidecar_count += 1
            if sidecar_has_usable_landmarks(sidecar_path):
                anatomical_landmark_ready_count += 1
            else:
                anatomical_missing_landmarks_count += 1

        if anatomical_missing_landmarks_count > 0:
            failure_reasons.append(
                "Anatomical MRI de-identification requires usable landmark metadata in the BIDS sidecar "
                "for every supported T1w/FLASH anatomical image. Add reviewed anatomical landmarks or "
                "use an explicitly reviewed external defacing workflow before rerunning."
            )
        else:
            warnings.append(
                "Visually review the defaced anatomical MRI outputs before public sharing."
            )

    if not supported_datatypes:
        failure_reasons.append(
            "No supported datatypes were found for this reviewed implementation."
        )

    summary = {
        "source_dataset_root": str(dataset_root),
        "destination_root": None,
        "dataset_name": dataset_description.get("Name") or dataset_root.name,
        "bids_version": dataset_description.get("BIDSVersion"),
        "subject_count": len(human_subject_ids),
        "all_subject_directory_count": len(subject_ids),
        "datatypes": datatypes,
        "supported_datatypes": supported_datatypes,
        "unsupported_datatypes": unsupported_datatypes,
        "anatomical_file_count": len(anatomical_images),
        "anatomical_sidecar_count": anatomical_sidecar_count,
        "anatomical_landmark_ready_count": anatomical_landmark_ready_count,
        "anatomical_missing_landmarks_count": anatomical_missing_landmarks_count,
        "anonymization_backend": "mne_bids.anonymize_dataset",
        "anonymization_mode": "non-destructive copy",
        "daysback": "auto",
        "random_state": 0,
        "subject_mapping_mode": (
            "deterministic internal remapping from sorted subject IDs to zero-padded numeric labels; "
            "`emptyroom` is preserved when present"
        ),
        "anat_defacing_mode": (
            "mne-bids anatomical defacing via anonymize_dataset"
            if "anat" in supported_datatypes
            else "not_applicable"
        ),
        "warnings": list(warnings),
    }

    failure_message = " ".join(failure_reasons) if failure_reasons else None
    internal_context = {
        "subject_ids": subject_ids,
        "supported_datatypes": supported_datatypes,
        "unsupported_datatypes": unsupported_datatypes,
    }
    return summary, warnings, failure_message, internal_context


def collect_subject_ids(dataset_root: Path) -> List[str]:
    subject_ids = []
    for path in sorted(dataset_root.glob("sub-*")):
        if not path.is_dir():
            continue
        subject_ids.append(path.name.removeprefix("sub-"))
    return subject_ids


def collect_datatypes(dataset_root: Path) -> List[str]:
    datatypes = set()
    for subject_dir in dataset_root.glob("sub-*"):
        if not subject_dir.is_dir():
            continue
        for candidate_dir in subject_dir.iterdir():
            if not candidate_dir.is_dir():
                continue
            if candidate_dir.name.startswith("ses-"):
                for datatype_dir in candidate_dir.iterdir():
                    if datatype_dir.is_dir():
                        datatypes.add(datatype_dir.name)
            else:
                datatypes.add(candidate_dir.name)
    return sorted(datatypes)


def collect_anatomical_images(dataset_root: Path) -> List[Path]:
    images: List[Path] = []
    for anat_dir in iter_datatype_dirs(dataset_root, "anat"):
        for suffix in ANATOMICAL_SUFFIXES:
            for extension in (".nii", ".nii.gz"):
                images.extend(
                    sorted(
                        path
                        for path in anat_dir.glob(f"*_{suffix}{extension}")
                        if path.is_file()
                    )
                )
    return images


def iter_datatype_dirs(dataset_root: Path, datatype: str) -> Sequence[Path]:
    datatype_dirs: List[Path] = []
    for subject_dir in dataset_root.glob("sub-*"):
        if not subject_dir.is_dir():
            continue
        for candidate_dir in subject_dir.iterdir():
            if not candidate_dir.is_dir():
                continue
            if candidate_dir.name == datatype:
                datatype_dirs.append(candidate_dir)
                continue
            if candidate_dir.name.startswith("ses-"):
                nested_dir = candidate_dir / datatype
                if nested_dir.is_dir():
                    datatype_dirs.append(nested_dir)
    return datatype_dirs


def anatomical_sidecar_path(image_path: Path) -> Path:
    if image_path.name.endswith(".nii.gz"):
        base_name = image_path.name[:-7]
    else:
        base_name = image_path.stem
    return image_path.with_name(f"{base_name}.json")


def sidecar_has_usable_landmarks(sidecar_path: Path) -> bool:
    if not sidecar_path.exists():
        return False

    try:
        payload = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False

    if not isinstance(payload, dict):
        return False

    for key, value in payload.items():
        if not key.startswith(LANDMARK_KEY_PREFIX):
            continue
        if has_required_landmarks(value):
            return True
    return False


def has_required_landmarks(value: Any) -> bool:
    if not isinstance(value, dict):
        return False

    for landmark_name in ("LPA", "NAS", "RPA"):
        coordinates = value.get(landmark_name)
        if not isinstance(coordinates, list) or len(coordinates) != 3:
            return False
        if not all(isinstance(item, (int, float)) for item in coordinates):
            return False
    return True


def resolve_destination(
    *,
    dataset_root: Path,
    dataset_name: str,
    report_root: Path,
    destination_value: Optional[str],
) -> Tuple[Optional[Path], Optional[str]]:
    if destination_value:
        destination_root = Path(destination_value).expanduser().resolve()
    else:
        dataset_slug = slugify(dataset_name or dataset_root.name)
        destination_root = (
            report_root.resolve().parent / "deidentified" / f"{dataset_slug}-deidentified"
        ).resolve()

    if destination_root == dataset_root:
        return None, (
            "Destination must differ from the source dataset root because this skill creates "
            "a non-destructive copy."
        )

    if destination_root.is_relative_to(dataset_root) or dataset_root.is_relative_to(destination_root):
        return None, (
            "Destination must not overlap the source dataset tree. Choose a sibling directory "
            "outside the original BIDS root."
        )

    if destination_root.exists() and destination_root.is_file():
        return None, f"Destination {destination_root} is a file. Provide a directory path instead."

    if destination_root.exists() and any(destination_root.iterdir()):
        return None, (
            f"Destination {destination_root} already exists and is not empty. "
            "Choose a fresh location before rerunning."
        )

    destination_root.parent.mkdir(parents=True, exist_ok=True)
    return destination_root, None


def load_mne_bids_module() -> Tuple[Optional[Any], Optional[str]]:
    try:
        return importlib.import_module("mne_bids"), None
    except ImportError:
        return (
            None,
            (
                "MNE-BIDS is not installed. Install the core dependency `mne-bids` to run "
                "deidentify-human-neuro."
            ),
        )


def build_subject_mapping(subject_ids: Sequence[str]) -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    human_subject_ids = [subject_id for subject_id in subject_ids if subject_id != "emptyroom"]
    width = max(3, len(str(len(human_subject_ids) or 1)))

    for index, subject_id in enumerate(sorted(human_subject_ids), start=1):
        mapping[subject_id] = f"{index:0{width}d}"

    if "emptyroom" in subject_ids:
        mapping["emptyroom"] = "emptyroom"
    return mapping


def anonymize_dataset(
    *,
    mne_bids_module: Any,
    dataset_root: Path,
    destination_root: Path,
    datatypes: Sequence[str],
    subject_mapping: Dict[str, str],
) -> Tuple[Dict[str, Any], Optional[str]]:
    started_at = now_utc()
    stdout_buffer = StringIO()
    stderr_buffer = StringIO()
    failure_message: Optional[str] = None

    try:
        with redirect_stdout(stdout_buffer), redirect_stderr(stderr_buffer):
            mne_bids_module.anonymize_dataset(
                bids_root_in=str(dataset_root),
                bids_root_out=str(destination_root),
                daysback="auto",
                subject_mapping=subject_mapping,
                datatypes=list(datatypes),
                random_state=0,
            )
    except Exception as exc:  # pragma: no cover - exercised via tests through monkeypatched module
        failure_message = sanitize_privacy_text(
            f"MNE-BIDS anonymization failed: {exc.__class__.__name__}: {exc}"
        )

    completed_at = now_utc()
    operation_record = {
        "backend": "mne_bids.anonymize_dataset",
        "started_at_utc": started_at,
        "completed_at_utc": completed_at,
        "parameters": {
            "bids_root_in": str(dataset_root),
            "bids_root_out": str(destination_root),
            "daysback": "auto",
            "datatypes": list(datatypes),
            "random_state": 0,
            "subject_mapping": "<withheld deterministic mapping>",
        },
        "stdout": sanitize_privacy_text(stdout_buffer.getvalue()),
        "stderr": sanitize_privacy_text(stderr_buffer.getvalue()),
        "error": failure_message,
    }
    return operation_record, failure_message


def determine_status(
    *,
    input_error: Optional[str],
    destination_error: Optional[str],
    preflight_error: Optional[str],
    tooling_message: Optional[str],
    warnings: Sequence[str],
) -> Tuple[str, int, str]:
    if input_error:
        return "tooling_error", TOOLING_ERROR_EXIT_CODE, input_error
    if destination_error:
        return "tooling_error", TOOLING_ERROR_EXIT_CODE, destination_error
    if tooling_message:
        return "tooling_error", TOOLING_ERROR_EXIT_CODE, tooling_message
    if preflight_error:
        return "failed", DEIDENTIFY_ERROR_EXIT_CODE, preflight_error
    if warnings:
        return (
            "passed_with_warnings",
            SUCCESS_EXIT_CODE,
            f"De-identification completed with {len(warnings)} warning(s) requiring review.",
        )
    return "passed", SUCCESS_EXIT_CODE, "De-identification completed successfully."


def build_next_actions(
    *,
    status: str,
    primary_message: str,
    summary: Dict[str, Any],
    warnings: Sequence[str],
) -> List[str]:
    if status == "tooling_error":
        return [
            primary_message,
            "Provide a local BIDS root, a fresh destination path, and install `mne-bids` before rerunning.",
            "Keep the destination outside the source dataset tree so the workflow remains non-destructive.",
        ]

    if status == "failed":
        actions = [
            primary_message,
            "Review the support matrix in skills/deidentify-human-neuro/SKILL.md and rerun only on `meg`, `eeg`, `ieeg`, and landmark-ready `anat` data.",
        ]
        if summary.get("anatomical_missing_landmarks_count", 0) > 0:
            actions.append(
                "Add reviewed `AnatomicalLandmarkCoordinates*` metadata for each supported anatomical series or use an explicitly reviewed external/manual defacing workflow such as pydeface before rerunning."
            )
        if summary.get("unsupported_datatypes"):
            actions.append(
                "Split unsupported datatypes into a separate workflow rather than partially anonymizing this mixed dataset."
            )
        return actions

    actions = []
    destination_root = summary.get("destination_root")
    if destination_root:
        actions.append(
            f"Run bids-validate on `{destination_root}` before any downstream processing or public release."
        )
    actions.append(
        "Review metadata files such as participants.tsv, scans.tsv, README, and dataset_description.json for residual direct identifiers before sharing."
    )
    if "anat" in summary.get("supported_datatypes", []):
        actions.append(
            "Visually review the defaced anatomical MRI outputs before public sharing."
        )
    if warnings:
        actions.extend(warnings)
    actions.append(
        "Retain this report bundle as the provenance record for the de-identification workflow."
    )
    return actions


def write_skill_outputs(
    *,
    report_root: Path,
    run_record: Dict[str, Any],
    summary: Dict[str, Any],
    warnings: Sequence[str],
    operation_record: Dict[str, Any],
    claw_command: Sequence[str],
    primary_message: str,
    started_at: str,
    completed_at: str,
) -> None:
    write_json(report_root / SUMMARY_RELATIVE_PATH, summary)
    write_json(
        report_root / PROVENANCE_RELATIVE_PATH,
        {
            "skill": "deidentify-human-neuro",
            "status": run_record["status"],
            "message": primary_message,
            "started_at_utc": started_at,
            "completed_at_utc": completed_at,
            "tools": {
                "mne_bids_version": safe_version("mne-bids"),
            },
            "operation": operation_record,
            "summary": summary,
            "warnings": list(warnings),
        },
    )
    write_json(report_root / "result.json", run_record)
    write_json(
        report_root / "qc.json",
        {
            "deidentification": {
                "status": run_record["status"],
                "subject_count": summary.get("subject_count"),
                "supported_datatypes": summary.get("supported_datatypes", []),
                "unsupported_datatypes": summary.get("unsupported_datatypes", []),
                "anatomical_file_count": summary.get("anatomical_file_count"),
                "anatomical_landmark_ready_count": summary.get("anatomical_landmark_ready_count"),
                "anatomical_missing_landmarks_count": summary.get(
                    "anatomical_missing_landmarks_count"
                ),
                "warnings": list(warnings),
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
            primary_message=primary_message,
        ),
    )
    write_text(
        report_root / "reproducibility" / "commands.sh",
        render_commands(
            claw_command=claw_command,
            summary=summary,
            operation_record=operation_record,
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
            warnings=warnings,
            started_at=started_at,
            completed_at=completed_at,
        ),
    )
    write_checksums(report_root)


def build_dataset_manifest(summary: Dict[str, Any]) -> Dict[str, Any]:
    source_root = summary.get("source_dataset_root")
    destination_root = summary.get("destination_root")
    datasets = []

    if source_root:
        datasets.append(
            {
                "name": summary.get("dataset_name"),
                "standard": "BIDS",
                "source": "local",
                "kind": "bids-root",
                "role": "input",
                "path": source_root,
                "bids_version": summary.get("bids_version"),
                "subject_count": summary.get("subject_count"),
                "datatypes": summary.get("datatypes", []),
            }
        )

    if destination_root and Path(destination_root).exists():
        datasets.append(
            {
                "name": f"{summary.get('dataset_name')} (de-identified copy)",
                "standard": "BIDS",
                "source": "local",
                "kind": "deidentified-bids-root",
                "role": "output",
                "path": destination_root,
                "derived_from": source_root,
                "bids_version": summary.get("bids_version"),
                "subject_count": summary.get("subject_count"),
                "datatypes": summary.get("supported_datatypes", []),
                "anonymization_backend": summary.get("anonymization_backend"),
                "anat_defacing_mode": summary.get("anat_defacing_mode"),
            }
        )

    return {"datasets": datasets}


def render_report(
    *,
    run_record: Dict[str, Any],
    summary: Dict[str, Any],
    warnings: Sequence[str],
    primary_message: str,
) -> str:
    lines = [
        "# deidentify-human-neuro report",
        "",
        "## De-identification Outcome",
        f"- Status: `{run_record['status']}`",
        f"- Message: {primary_message}",
        f"- Source dataset root: `{summary.get('source_dataset_root')}`",
        f"- Destination root: `{summary.get('destination_root') or 'not created'}`",
        f"- Subject count: {summary.get('subject_count', 0)}",
        f"- Anonymization backend: `{summary.get('anonymization_backend')}`",
        f"- Anonymization mode: `{summary.get('anonymization_mode')}`",
        "",
        "## Dataset Summary",
        f"- Dataset name: {summary.get('dataset_name') or 'unknown'}",
        f"- Declared BIDS version: {summary.get('bids_version') or 'unknown'}",
        f"- Datatypes detected: {format_list(summary.get('datatypes', []))}",
        f"- Supported datatypes: {format_list(summary.get('supported_datatypes', []))}",
        f"- Unsupported datatypes: {format_list(summary.get('unsupported_datatypes', []))}",
        "",
        "## Anatomical MRI Readiness",
        f"- Anatomical file count: {summary.get('anatomical_file_count', 0)}",
        f"- Landmark-ready anatomical files: {summary.get('anatomical_landmark_ready_count', 0)}",
        f"- Anatomical files missing landmarks: {summary.get('anatomical_missing_landmarks_count', 0)}",
        f"- Anatomical defacing mode: `{summary.get('anat_defacing_mode')}`",
    ]

    if warnings:
        lines.extend(["", "## Warnings"])
        for warning in warnings:
            lines.append(f"- {warning}")

    lines.extend(["", "## Next Actions"])
    for action in run_record.get("next_actions", []):
        lines.append(f"- {action}")
    lines.append("")
    return "\n".join(lines)


def render_commands(
    *,
    claw_command: Sequence[str],
    summary: Dict[str, Any],
    operation_record: Dict[str, Any],
) -> str:
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", "", "# ClawNeuro invocation"]
    lines.append(shell_join(claw_command))
    lines.extend(["", "# Internal MNE-BIDS invocation summary"])

    if operation_record.get("backend"):
        lines.append(
            "# "
            "mne_bids.anonymize_dataset("
            f"bids_root_in={shlex.quote(str(summary.get('source_dataset_root')))}, "
            f"bids_root_out={shlex.quote(str(summary.get('destination_root')))}, "
            "daysback='auto', "
            "subject_mapping=<withheld deterministic mapping>, "
            f"datatypes={list(summary.get('supported_datatypes', []))}, "
            "random_state=0)"
        )
    else:
        lines.append("# MNE-BIDS anonymization was not executed.")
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
    for dependency in ("mne-bids", "pybids", "nibabel", "PyYAML"):
        lines.append(f"  {dependency.replace('-', '_')}: {json.dumps(safe_version(dependency))}")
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
        f"- Source dataset root: {summary.get('source_dataset_root')}",
        f"- Destination root: {summary.get('destination_root') or 'not created'}",
        f"- Subject count: {summary.get('subject_count', 0)}",
        f"- Supported datatypes: {format_list(summary.get('supported_datatypes', []))}",
        f"- Unsupported datatypes: {format_list(summary.get('unsupported_datatypes', []))}",
        f"- Anatomical file count: {summary.get('anatomical_file_count', 0)}",
        f"- Anatomical files missing landmarks: {summary.get('anatomical_missing_landmarks_count', 0)}",
        f"- Warnings: {len(warnings)}",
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


def write_json(path: Path, payload: Any) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def empty_summary(
    input_value: Optional[str],
    dataset_root: Optional[Path],
    dataset_description: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "source_dataset_root": str(dataset_root) if dataset_root else input_value,
        "destination_root": None,
        "dataset_name": dataset_description.get("Name"),
        "bids_version": dataset_description.get("BIDSVersion"),
        "subject_count": 0,
        "all_subject_directory_count": 0,
        "datatypes": [],
        "supported_datatypes": [],
        "unsupported_datatypes": [],
        "anatomical_file_count": 0,
        "anatomical_sidecar_count": 0,
        "anatomical_landmark_ready_count": 0,
        "anatomical_missing_landmarks_count": 0,
        "anonymization_backend": "mne_bids.anonymize_dataset",
        "anonymization_mode": "non-destructive copy",
        "daysback": "auto",
        "random_state": 0,
        "subject_mapping_mode": (
            "deterministic internal remapping from sorted subject IDs to zero-padded numeric labels; "
            "`emptyroom` is preserved when present"
        ),
        "anat_defacing_mode": "not_applicable",
        "warnings": [],
    }


def empty_operation_record() -> Dict[str, Any]:
    return {
        "backend": None,
        "started_at_utc": None,
        "completed_at_utc": None,
        "parameters": {},
        "stdout": "",
        "stderr": "",
        "error": None,
    }


def slugify(value: str) -> str:
    text = re.sub(r"[^A-Za-z0-9]+", "-", value.strip().lower()).strip("-")
    return text or "dataset"


def sanitize_privacy_text(value: str) -> str:
    sanitized = SUBJECT_LABEL_PATTERN.sub("sub-<redacted>", value)
    return sanitized.strip()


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
