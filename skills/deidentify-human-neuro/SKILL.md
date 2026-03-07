---
name: deidentify-human-neuro
description: Creates a de-identified copy of human neuro data and records the anonymization/defacing
  path.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- privacy
- deidentification
- human-data
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install: []
    trigger_keywords:
    - anonymize
    - deface
    - deidentify
    - share human data
status: scaffolded
priority: tier-a
---

# deidentify-human-neuro

## Why This Exists

Human data sharing is one of the highest-risk parts of neuroscience reproducibility. De-identification must be a first-class, explicit workflow step.

## Core Capabilities

1. Create non-destructive de-identified copies of supported human datasets.
2. Apply supported anonymization / defacing workflows.
3. Log what was changed, what was unsupported, and what still requires human review.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| BIDS dataset | directory | dataset root | human BIDS data |
| Anatomical MRI | BIDS anat files | supported anatomical images | defacing path when supported |

## Workflow

1. Detect whether the input likely contains human data.
2. Create a copied working tree rather than rewriting in place by default.
3. Apply supported anonymization / defacing utilities.
4. Emit a transformation report with warnings and limitations.

## CLI Reference

```bash
python clawneuro.py run deidentify-human-neuro --input <path-or-accession> --output report/
python clawneuro.py run deidentify-human-neuro --demo --output report/
```

## Demo

The demo should be documentation-first unless a small, already-public de-identification example is added safely.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Any de-identification records, defacing logs, or privacy notes should live under `tables/` or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- MNE-BIDS anonymization utilities where applicable

### Optional
- reviewed MRI defacing backend

## Safety

- local-first by default
- no fabricated numerical results
- explicit logging of network actions
- errors should be actionable, not vague

## Integration with Neuro Orchestrator

- Gatekeeper before public sharing or archive publication helpers.
- Often chained before `fmri-pipeline` release workflows on human data.

## Citations / Upstream Tools

- MNE-BIDS
- OpenNeuro privacy guidance
