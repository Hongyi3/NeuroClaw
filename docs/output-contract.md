# Output Contract

## Purpose

ClawNeuro workflows should converge on one canonical report bundle so results, QC, reproducibility artifacts, and provenance are reviewable in a consistent place.

This document is the normative definition of that bundle. Skills should reference this file instead of redefining the top-level tree.

## Required structure

```text
report/
├── report.md
├── result.json
├── qc.json
├── figures/
├── tables/
├── reproducibility/
│   ├── commands.sh
│   ├── environment.yml
│   ├── checksums.sha256
│   └── analysis_log.md
└── provenance/
    ├── dataset_manifest.json
    └── ro-crate-metadata.json
```

## Optional additions

- `provenance/nidm/` should be created only when a workflow emits NIDM-compatible provenance artifacts.
- Skill-specific artifacts should live under `figures/`, `tables/`, or `provenance/` rather than introducing new top-level folders.

## Scaffold placeholder policy

Until a skill is fully implemented, ClawNeuro may initialize this bundle with placeholders to make the contract explicit.

- `report.md` is a heading-only stub.
- `result.json` and `qc.json` are minimal valid JSON objects.
- `provenance/dataset_manifest.json` starts as `{"datasets": []}`.
- `provenance/ro-crate-metadata.json` is an empty JSON object placeholder, not a valid RO-Crate export.
- Files in `reproducibility/` are text stubs for later population with exact commands, environment details, checksums, and run logs.

These placeholders document structure only. They are not scientific outputs and must not be reported as completed analysis artifacts.

## Implementation note

Use `output_contract.initialize_report_bundle(...)` to create this tree in scaffolded or real workflows. The helper creates missing paths without overwriting existing files.
