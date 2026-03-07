---
name: eegmeg-pipeline
description: Runs a curated BIDS-based EEG/MEG/iEEG preprocessing and QC workflow.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- eeg
- meg
- ieeg
- bids
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - EEG
    - MEG
    - iEEG
    - MNE
    - preprocess
status: scaffolded
priority: tier-b
---

# eegmeg-pipeline

## Why This Exists

BIDS-based electrophysiology is one of the largest and most mature open-science lanes in neuroscience, but it belongs right after the standards/archive foundation is solid.

## Core Capabilities

1. Validate BIDS electrophysiology inputs.
2. Run a curated MNE-based preprocessing path.
3. Emit QC reports and reproducibility artifacts.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| BIDS EEG/MEG/iEEG dataset | directory | dataset root | primary input |
| OpenNeuro accession | string | public BIDS data | via fetch chain |

## Workflow

1. Validate the BIDS dataset and determine the relevant modality lane.
2. Run the reviewed default preprocessing configuration.
3. Capture QC outputs and machine-readable summaries.
4. Assemble the report bundle.

## CLI Reference

```bash
python clawneuro.py run eegmeg-pipeline --input <path-or-accession> --output report/
python clawneuro.py run eegmeg-pipeline --demo --output report/
```

## Demo

Use a small public MEG or EEG BIDS dataset for the initial smoke benchmark.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any EEG/MEG/iEEG QC plots, derived tables, or pipeline metadata should live under `figures/`, `tables/`, or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- MNE-Python
- MNE-BIDS
- MNE-BIDS-Pipeline

### Optional
- MNE-ICALabel for later artifact labeling support

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Depends on `bids-validate` and often `openneuro-fetch`.
- Can later feed group-level reporting or archive publication helpers.

## Citations / Upstream Tools

- MNE-Python
- MNE-BIDS
- MNE-BIDS-Pipeline
- BIDS
