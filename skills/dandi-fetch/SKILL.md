---
name: dandi-fetch
description: Fetches public DANDI dandisets or assets reproducibly and records archive
  provenance.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- dandi
- nwb
- archive
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - DANDI
    - dandiset
    - download NWB
    - public neurophysiology
status: scaffolded
priority: tier-a
---

# dandi-fetch

## Why This Exists

DANDI is the obvious public archive for NWB workflows. Reproducible access to dandisets is essential for demos, benchmarks, and method papers.

## Core Capabilities

1. Resolve dandiset identifiers.
2. Fetch entire dandisets or selected assets depending on workflow needs.
3. Record accession, version, and retrieval path in provenance outputs.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| DANDI accession | e.g. 000623 | dandiset ID | primary input |
| Asset path | relative path | optional specific file | selective fetch mode |

## Workflow

1. Normalize the dandiset identifier and requested version if provided.
2. Fetch metadata or content using a reviewed client path.
3. Record archive provenance and local output path.
4. Return a local or streamable asset reference for downstream skills.

## CLI Reference

```bash
python clawneuro.py run dandi-fetch --input <path-or-accession> --output report/
python clawneuro.py run dandi-fetch --demo --output report/
```

## Demo

A demo should fetch metadata for a known public dandiset and show the provenance record even before content download is fully implemented.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any DANDI-specific accession metadata or transfer records should live under `tables/` or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- DANDI client

### Optional
- ROS3 streaming path for direct remote reads where appropriate

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Often chained into `nwb-convert-validate` or `spike-pipeline`.
- Core dependency for public NWB benchmarks.

## Citations / Upstream Tools

- DANDI
- NWB
