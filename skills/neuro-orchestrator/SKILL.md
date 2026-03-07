---
name: neuro-orchestrator
description: Routes neuroscience inputs and intents to the smallest correct standards-aware
  skill.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- orchestrator
- bids
- nwb
- reproducibility
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - route
    - orchestrate
    - what skill
    - analyze dataset
    - plan workflow
status: scaffolded
priority: tier-a
---

# neuro-orchestrator

## Why This Exists

Without an orchestrator, agents tend to guess, over-scope, or bypass validation. This skill exists to inspect the input, choose the right workflow, and assemble the final report without doing the science itself.

## Core Capabilities

1. Detect whether an input is BIDS, NWB, public archive metadata, or raw/native data.
2. Plan a minimal multi-skill execution chain.
3. Assemble a unified report and provenance bundle from downstream skill outputs.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| BIDS dataset | directory | dataset root | validated or routed to BIDS gatekeepers |
| NWB file | .nwb | file path | validated or routed to NWB gatekeepers |
| Archive identifier | OpenNeuro / DANDI accession | accession string | routed to fetch skill |
| Natural language request | plain text | task intent | used only for routing and packaging |

## Workflow

1. Inspect the input structure and declared task.
2. Route through BIDS or NWB gatekeepers before any real analysis.
3. Invoke the smallest correct downstream skill or skill chain.
4. Assemble `report.md`, machine-readable summaries, and provenance artifacts.

## CLI Reference

```bash
python clawneuro.py run neuro-orchestrator --input <path-or-accession> --output report/
python clawneuro.py run neuro-orchestrator --demo --output report/
```

## Demo

A demo should accept either a public accession or a local standards-compliant input and print the planned skill chain before implementation matures.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any orchestration plan summaries or chain metadata should live under `tables/` or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- Python standard library for initial scaffold

### Optional
- Pydantic or similar config validation layer for future typed plans

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Entry point for uncertain or multi-step user requests.
- Chains into `bids-validate`, `openneuro-fetch`, `deidentify-human-neuro`, `nwb-convert-validate`, `dandi-fetch`, and modality pipelines.
- Must never replace downstream numerical tools.

## Citations / Upstream Tools

- BIDS
- NWB
- OpenNeuro
- DANDI
