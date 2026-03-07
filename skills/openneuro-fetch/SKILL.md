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
      bins:
      - openneuro
      - git
      env: []
      config: []
    install: []
    trigger_keywords:
    - OpenNeuro
    - download dataset
    - ds0
    - public BIDS
status: implemented
priority: tier-a
---

# openneuro-fetch

## Why This Exists

Public benchmarks and tutorials should rely on reproducible archive access rather than ad hoc manual downloads.

## Core Capabilities

1. Resolve OpenNeuro accessions.
2. Download or stage public BIDS datasets reproducibly into a deterministic local path.
3. Record accession, snapshot/tag, commit hash, remote URL, and destination path for provenance.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| OpenNeuro accession | e.g. ds004798 | dataset accession | primary input |
| Destination directory | path | output path | where the dataset should land |

## Workflow

1. Normalize and validate the accession string.
2. Resolve a deterministic destination path or honor an explicit destination override.
3. Fetch the dataset using the OpenNeuro CLI and record the network action explicitly.
4. Optionally pin a published snapshot tag and optionally hydrate annexed content.
5. Record provenance including accession, snapshot metadata, git commit hash, remote URL, and local destination.
6. Return a local dataset path for downstream skills.

## CLI Reference

```bash
python clawneuro.py run openneuro-fetch --input ds000246 --output report/
python clawneuro.py run openneuro-fetch --input ds000246 --snapshot 1.0.0 --output report/
python clawneuro.py run openneuro-fetch --demo --hydrate-annex --output report/
```

Current implementation notes:
- `--input` must be a published OpenNeuro accession matching `ds000246`-style formatting unless `--demo` is used.
- `--destination` defaults to `<report-parent>/datasets/<accession>` to keep local fetch paths deterministic.
- `--snapshot` records and checks out a published git tag when provided.
- `--hydrate-annex` is optional and uses `datalad get .` when available, otherwise `git-annex get .`.
- `--output` is required because the skill always writes the canonical report bundle.

## Demo

The smoke demo resolves to OpenNeuro `ds000246`. Run:

```bash
python clawneuro.py run openneuro-fetch --demo --output report/
```

This should materialize a local checkout at `report/../datasets/ds000246`, record the resolved snapshot/commit provenance, and leave a bundle that can be chained directly into `bids-validate`.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Issue-specific artifacts:
- `tables/openneuro_fetch_summary.json` for accession, destination, snapshot, commit, remote, and hydration summary data
- `provenance/openneuro_fetch.json` for captured archive/git commands, network actions, and provenance details
- `provenance/dataset_manifest.json` updated with the fetched OpenNeuro checkout
- `qc.json` limited to fetch/provenance status fields rather than fabricated scientific metrics
- `report.md` with a concise fetch summary, warnings, and next actions
- `reproducibility/commands.sh`, `environment.yml`, `analysis_log.md`, and `checksums.sha256` populated for the run

## Dependencies

### Required
- OpenNeuro CLI
- git

### Optional
- DataLad for annex hydration of checkout content
- git-annex as a lower-level annex hydration fallback

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- deterministic destination handling to avoid ambiguous overwrites
- errors should be actionable, not vague
- no private-data upload path is implied by this public-archive fetcher

## Integration with Neuro Orchestrator

- Typically chained into `bids-validate`.
- Feeds `eegmeg-pipeline` and `fmri-pipeline` through the BIDS gatekeeper.
- Returns a local checkout path plus snapshot provenance for downstream routing and benchmark freezing.

## Citations / Upstream Tools

- OpenNeuro
- DataLad
- git-annex
