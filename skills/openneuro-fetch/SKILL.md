---
name: openneuro-fetch
description: Fetches public OpenNeuro datasets reproducibly and records accession/version
  provenance.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- openneuro
- bids
- archive
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - OpenNeuro
    - download dataset
    - ds0
    - public BIDS
status: scaffolded
priority: tier-a
---

# openneuro-fetch

## Why This Exists

Public benchmarks and tutorials should rely on reproducible archive access rather than ad hoc manual downloads.

## Core Capabilities

1. Resolve OpenNeuro accessions.
2. Download or stage public BIDS datasets reproducibly.
3. Record accession, version/hash, and destination path for provenance.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| OpenNeuro accession | e.g. ds004798 | dataset accession | primary input |
| Destination directory | path | output path | where the dataset should land |

## Workflow

1. Normalize and validate the accession string.
2. Fetch the dataset using a reviewed archive access path.
3. Record provenance including accession and any frozen snapshot metadata.
4. Return a local dataset path for downstream skills.

## CLI Reference

```bash
python clawneuro.py run openneuro-fetch --input <path-or-accession> --output report/
python clawneuro.py run openneuro-fetch --demo --output report/
```

## Demo

The demo should fetch a small public OpenNeuro dataset into a temporary directory and emit a concise provenance summary.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any OpenNeuro accession metadata or transfer records should live under `tables/` or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- OpenNeuro CLI

### Optional
- DataLad for snapshot-aware local management

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Typically chained into `bids-validate`.
- Feeds `eegmeg-pipeline` and `fmri-pipeline` through the BIDS gatekeeper.

## Citations / Upstream Tools

- OpenNeuro
- DataLad
