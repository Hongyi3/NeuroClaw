---
name: bids-validate
description: Validates BIDS datasets and emits a fix-oriented metadata and compliance
  report.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- bids
- validation
- metadata
metadata:
  openclaw:
    requires:
      bins:
      - bids-validator
      - bids-validator-deno
      env: []
      config: []
    install:
    - python -m pip install pybids bids-validator-deno
    trigger_keywords:
    - BIDS
    - validate dataset
    - metadata summary
    - openneuro check
status: implemented
priority: tier-a
---

# bids-validate

## Why This Exists

BIDS is the structural contract for neuroimaging and many electrophysiology workflows. Analyses should not begin before dataset structure and metadata are checked.

## Core Capabilities

1. Run BIDS validation and capture validator outputs.
2. Summarize key dataset metadata for routing and reporting.
3. Translate failures into actionable next steps.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| BIDS dataset | directory | dataset root with `dataset_description.json` | primary input |
| Archive clone | directory | downloaded OpenNeuro snapshot | local-only path after `openneuro-fetch` |

## Workflow

1. Confirm the input looks like a BIDS root.
2. Run the BIDS Validator CLI and capture structured JSON output under provenance.
3. Use PyBIDS with `validate=False` to summarize subjects, sessions, tasks, and datatypes without masking validator findings.
4. Emit a fix-oriented report, structural QC counts, reproducibility logs, and a machine-readable metadata summary.

## CLI Reference

```bash
python clawneuro.py run bids-validate --input <local-bids-root> --output report/
python clawneuro.py run bids-validate --demo --output report/
```

Current implementation notes:
- `--input` must be an existing local directory.
- accession strings are intentionally out of scope until `openneuro-fetch` is implemented.
- `--output` is required because the skill always writes the canonical report bundle.

## Demo

Use OpenNeuro `ds000246` as the smoke demo contract for this skill. In issue `0004`, demo mode is documentation-only: materialize the dataset locally with `openneuro-fetch` once issue `0005` lands, then run `bids-validate` on that local snapshot to capture validator status plus a metadata summary.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Issue-specific artifacts:
- `tables/bids_summary.json` for machine-readable dataset metadata
- `provenance/bids_validator.json` for captured validator JSON plus command metadata
- `provenance/dataset_manifest.json` updated with the inspected local BIDS root
- `qc.json` limited to structural validation counts only
- `report.md` with fix-oriented findings and next actions
- `reproducibility/commands.sh`, `environment.yml`, `analysis_log.md`, and `checksums.sha256` populated for the run

## Dependencies

### Required
- BIDS Validator (`bids-validator` or `bids-validator-deno`)
- PyBIDS

### Optional
- pybids-reports for future auto-report integration

## Safety

- local-first by default
- no fabricated numerical results or QC metrics
- no network fetches inside this skill
- explicit logging of validator commands, environment details, and generated checksums
- errors should be actionable, not vague
- failures to locate a local BIDS root or validator dependency must be explicit and reviewable

## Integration with Neuro Orchestrator

- Gatekeeper for `eegmeg-pipeline` and `fmri-pipeline`.
- Frequently chained after `openneuro-fetch`.
- Can also be called directly on lab-local BIDS roots.
- Returns a non-zero exit code when structural errors or tooling failures should block downstream routing.

## Citations / Upstream Tools

- BIDS
- PyBIDS
- OpenNeuro
