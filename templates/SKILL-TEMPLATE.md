---
name: your-skill-name
description: One-line description of what this neuroscience skill does.
version: 0.1.0
author: Your Name
license: MIT
tags:
  - neuroscience
  - standards
  - reproducibility
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords: []
status: scaffolded
priority: backlog
---

# your-skill-name

## Why This Exists

Describe the workflow gap this skill closes.

## Core Capabilities

1. Capability one
2. Capability two
3. Capability three

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| Example | `.example` | required metadata | notes |

## Workflow

1. Validate inputs.
2. Run the smallest correct upstream workflow.
3. Capture machine-readable outputs.
4. Assemble the report bundle.

## CLI Reference

```bash
python skills/your-skill-name/run.py --input <path> --output report/
python skills/your-skill-name/run.py --demo --output report/
```

## Demo

Describe the intended public demo and expected artifact set.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any skill-specific artifacts should live under `figures/`, `tables/`, or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- list required tools and why

### Optional
- list optional tools and graceful degradation behavior

## Safety

- local-first by default
- no hallucinated numerical results
- explicit network actions only
- document archive and privacy assumptions

## Integration with Neuro Orchestrator

- trigger conditions
- chaining partners
- follow-on skills

## Citations / Upstream Tools

List the standards, archives, and core tools this skill depends on.
