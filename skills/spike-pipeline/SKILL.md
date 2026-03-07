---
name: spike-pipeline
description: Runs a curated extracellular electrophysiology workflow and emits QC,
  figures, tables, and full provenance.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- ecephys
- spike-sorting
- nwb
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - spike sorting
    - Neuropixels
    - ecephys
    - units
    - quality metrics
status: scaffolded
priority: tier-a
---

# spike-pipeline

## Why This Exists

This is the first flagship analysis lane because it demonstrates that ClawNeuro can execute a real neuroscience pipeline on NWB-native public data and produce a reviewable bundle.

## Core Capabilities

1. Load standardized extracellular recordings.
2. Run a curated analysis pipeline via SpikeInterface-backed components.
3. Export QC figures, tables, and machine-readable summaries.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| NWB ecephys file | .nwb | recording data | preferred input |
| DANDI accession | string | public dandiset or asset | via fetch chain |

## Workflow

1. Confirm the input is appropriate for extracellular electrophysiology analysis.
2. Load the recording through a standard interface.
3. Run the reviewed default workflow and compute QC metrics.
4. Emit figures, tables, and the reproducibility bundle.

## CLI Reference

```bash
python clawneuro.py run spike-pipeline --input <path-or-accession> --output report/
python clawneuro.py run spike-pipeline --demo --output report/
```

## Demo

The first gold demo should run on a public NWB dataset and regenerate a small but meaningful QC bundle from one command.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any spike-sorting QC plots, unit tables, or pipeline provenance should live under `figures/`, `tables/`, or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- SpikeInterface

### Optional
- additional external sorters with explicit installation boundaries

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Usually follows `nwb-convert-validate` or `dandi-fetch`.
- First flagship pipeline targeted for benchmarked support.

## Citations / Upstream Tools

- SpikeInterface
- NWB
- DANDI
