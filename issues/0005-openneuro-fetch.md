# Issue 0005 — openneuro-fetch

## Goal
Create a reproducible OpenNeuro download skill.

## Backend target
- OpenNeuro CLI
- DataLad-aware snapshot handling where practical

## Deliverables
- accession resolution
- destination directory handling
- version / hash logging strategy
- demo instructions using a small OpenNeuro dataset

## Acceptance criteria
- accession is recorded in provenance
- fetched dataset path is deterministic
- network use is explicit and logged
