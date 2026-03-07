---
name: fmri-pipeline
description: Runs a curated BIDS-based fMRI QC and preprocessing workflow with analysis-ready
  outputs.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- fmri
- bids
- nipreps
- nilearn
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - fMRI
    - fmriprep
    - MRIQC
    - Nilearn
    - BIDS app
status: scaffolded
priority: tier-b
---

# fmri-pipeline

## Why This Exists

fMRI is central to academic neuroscience visibility, but the project should wrap trusted NiPreps and Nilearn components rather than reimplement preprocessing logic.

## Core Capabilities

1. Run QC-first BIDS fMRI workflows.
2. Capture fMRIPrep-generated reports and reviewed downstream summaries.
3. Package analysis-ready outputs with provenance.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| BIDS fMRI dataset | directory | dataset root | primary input |
| OpenNeuro accession | string | public BIDS data | via fetch chain |

## Workflow

1. Validate the BIDS dataset and check de-identification assumptions.
2. Run MRIQC or equivalent QC-first checks.
3. Run a curated fMRIPrep configuration.
4. Capture reports, summaries, and downstream analysis stubs.

## CLI Reference

```bash
python clawneuro.py run fmri-pipeline --input <path-or-accession> --output report/
python clawneuro.py run fmri-pipeline --demo --output report/
```

## Demo

Use a public OpenNeuro dataset as the gold benchmark once the foundation and de-identification lane are in place.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any MRIQC outputs, derived fMRI tables, or provenance exports should live under `figures/`, `tables/`, or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- MRIQC
- fMRIPrep
- Nilearn

### Optional
- NIDM export path for selected result types

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Depends on `bids-validate`, `openneuro-fetch`, and `deidentify-human-neuro` for public human workflows.
- Produces reports that should slot directly into the universal output contract.

## Citations / Upstream Tools

- MRIQC
- fMRIPrep
- NiPreps
- Nilearn
- BIDS
