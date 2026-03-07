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
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - BIDS
    - validate dataset
    - metadata summary
    - openneuro check
status: scaffolded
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
| BIDS dataset | directory | dataset root | primary input |
| Archive clone | directory | downloaded OpenNeuro snapshot | works after fetch |

## Workflow

1. Confirm the input looks like a BIDS root.
2. Run the validator and collect structured results.
3. Use PyBIDS or equivalent to summarize modalities, subjects, sessions, and tasks.
4. Emit a fix-oriented report and machine-readable metadata summary.

## CLI Reference

```bash
python clawneuro.py run bids-validate --input <path-or-accession> --output report/
python clawneuro.py run bids-validate --demo --output report/
```

## Demo

Use a small OpenNeuro BIDS dataset as the smoke demo. The demo should show validator status plus a short metadata summary.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any BIDS-specific summaries, validator exports, or supplemental artifacts should live under `tables/`, `figures/`, or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- BIDS Validator
- PyBIDS

### Optional
- pybids-reports for future auto-report integration

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Gatekeeper for `eegmeg-pipeline` and `fmri-pipeline`.
- Frequently chained after `openneuro-fetch`.
- Can also be called directly on lab-local BIDS roots.

## Citations / Upstream Tools

- BIDS
- PyBIDS
- OpenNeuro
