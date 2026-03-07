# Issue 0006 — deidentify-human-neuro

## Goal
Create the human neuro data anonymization / defacing lane.

## Backend target
- MNE-BIDS anonymization utilities for supported cases
- reviewed defacing path for anatomical MRI

## Deliverables
- clear scope for what is and is not anonymized
- report of transformations applied
- warnings for unsupported cases

## Acceptance criteria
- output is a copy, not an in-place destructive rewrite by default
- provenance records the anonymization path
- unsupported formats fail clearly
