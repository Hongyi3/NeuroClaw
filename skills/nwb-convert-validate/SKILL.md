---
name: nwb-convert-validate
description: Converts supported neurophysiology inputs to NWB and inspects schema
  and best-practice compliance.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- nwb
- conversion
- validation
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - NWB
    - convert to NWB
    - inspect NWB
    - neuroconv
status: scaffolded
priority: tier-a
---

# nwb-convert-validate

## Why This Exists

The neurophysiology lane is only trustworthy if raw or proprietary data are converted into a community standard and inspected before analysis.

## Core Capabilities

1. Detect supported source formats and map them into conversion configs.
2. Convert using standard NWB tooling.
3. Run schema and best-practices inspection and emit structured results.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| Raw/native neurophysiology data | vendor-specific | supported source paths | future format matrix |
| Existing NWB file | .nwb | file path | validation-only mode |

## Workflow

1. Identify whether the request is conversion or validation only.
2. Construct or load a curated conversion configuration.
3. Run conversion into NWB when required.
4. Inspect the resulting file with schema and best-practices validators.

## CLI Reference

```bash
python clawneuro.py run nwb-convert-validate --input <path-or-accession> --output report/
python clawneuro.py run nwb-convert-validate --demo --output report/
```

## Demo

Use a public example or DANDI-referenced sample to show validation output and machine-readable issue summaries.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any NWB validation summaries, inspector outputs, or conversion metadata should live under `tables/`, `figures/`, or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- NeuroConv
- PyNWB
- NWB Inspector

### Optional
- NWB Widgets for future visual inspection helpers

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Gatekeeper before `spike-pipeline` and future `ophys-pipeline`.
- Often paired with `dandi-fetch` in public workflows.

## Citations / Upstream Tools

- NWB
- PyNWB
- NeuroConv
- NWB Inspector
