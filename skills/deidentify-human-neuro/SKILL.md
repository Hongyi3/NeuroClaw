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
    install:
    - python -m pip install mne-bids
    trigger_keywords:
    - anonymize
    - deface
    - deidentify
    - share human data
status: implemented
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
| BIDS dataset | directory | local dataset root with `dataset_description.json` | only local BIDS roots are accepted in the current implementation |
| Anatomical MRI | BIDS `anat` files | T1w or FLASH images plus usable `AnatomicalLandmarkCoordinates*` sidecar metadata | defacing path is supported only when landmark metadata are present for every supported anatomical image |

## Workflow

1. Detect whether the input likely contains human data.
2. Create a copied working tree rather than rewriting in place by default.
3. Reject unsupported datatypes or anatomical MRI inputs that lack reviewed landmark metadata.
4. Run `mne_bids.anonymize_dataset(...)` with curated defaults only.
5. Emit a transformation report with warnings and limitations.

## CLI Reference

```bash
python clawneuro.py run deidentify-human-neuro --input <path-or-accession> --output report/
python clawneuro.py run deidentify-human-neuro --input <local-bids-root> --destination /tmp/deidentified-copy --output report/
python clawneuro.py run deidentify-human-neuro --demo --output report/
```

Current implementation notes:
- `--input` must be an existing local BIDS root.
- `--output` is required because the skill always writes the canonical report bundle.
- `--destination` defaults to `<report-parent>/deidentified/<dataset-name>-deidentified`.
- supported datatypes are limited to `meg`, `eeg`, `ieeg`, and landmark-ready `anat`.
- any presence of unsupported datatypes such as `func`, `dwi`, or `fmap` fails the run clearly rather than partially anonymizing the dataset.
- anatomical MRI support requires usable `AnatomicalLandmarkCoordinates*` sidecar metadata for every supported T1w/FLASH image.
- the subject remapping strategy is deterministic and internal; the original-to-anonymized mapping is intentionally not written into report artifacts.

## Demo

The current demo is documentation-only. Prepare a local public BIDS example first, then rerun the skill with `--input <local-bids-root>`.

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Issue-specific artifacts:
- `tables/deidentify_summary.json` for datatype support assessment, subject counts, anonymization mode, and anatomical readiness checks
- `provenance/deidentify_human_neuro.json` for the MNE-BIDS operation record, curated parameters, and warnings
- `provenance/dataset_manifest.json` updated with both the source BIDS root and the derived de-identified copy
- `qc.json` limited to transformation counts and support/failure status fields rather than fabricated QC metrics
- `report.md` with privacy-aware status, limitations, and next actions
- `reproducibility/commands.sh`, `environment.yml`, `analysis_log.md`, and `checksums.sha256` populated for the run

## Dependencies

### Required
- MNE-BIDS

### Optional
- pydeface as a reviewed external/manual MRI defacing helper when anatomical landmark metadata are unavailable

## Safety

- local-first by default
- no fabricated numerical results
- no network actions inside this skill
- errors should be actionable, not vague
- output is a copy by default, not an in-place rewrite
- unsupported datatypes fail clearly instead of being silently skipped
- anatomical MRI defacing still requires human review before public release
- the original-to-anonymized subject mapping is intentionally withheld from report artifacts

## Integration with Neuro Orchestrator

- Gatekeeper before public sharing or archive publication helpers.
- Often chained before `fmri-pipeline` release workflows on human data.
- Can be chained after `openneuro-fetch` once a public BIDS dataset has been materialized locally.
- Returns a local de-identified BIDS root plus provenance artifacts for downstream validation.

## Citations / Upstream Tools

- MNE-BIDS
- OpenNeuro privacy guidance
- pydeface
