# M02 — Standards and Archive Layer

Milestone ID: `M02`
Milestone Title: `Standards and Archive Layer`

## Objective
Make BIDS and NWB validation, public archive access, and human-data handling first-class workflows so later pipelines sit on trusted standards and provenance-aware intake.

## Why This Milestone Matters Scientifically and Strategically
This milestone establishes ClawNeuro's credibility as a standards-native, local-first neuroinformatics execution layer. Without explicit BIDS/NWB gatekeepers and reproducible OpenNeuro/DANDI access, later pipeline claims would lack the archive-native and reviewable foundation that distinguishes the project academically and strategically.

## In-Scope Issues
- [x] `0004 — bids-validate`
- [x] `0005 — openneuro-fetch`
- [x] `0006 — deidentify-human-neuro`
- [x] `0007 — nwb-convert-validate`
- [ ] `0008 — dandi-fetch`

## Out-of-Scope Work
- Benchmark-complete support claims for downstream analysis pipelines
- Release automation, citation polish, and software paper preparation
- New modalities, plugin lanes, or custom neuroscience data formats

## Entry Criteria
- M01 foundation and governance work is complete and reviewable.
- Catalog generation, scaffold validation, baseline tests, and skill discovery are available.

## Exit Criteria
- Issues `0004` through `0008` are complete and reviewable.
- BIDS/NWB validation and OpenNeuro/DANDI access are exposed through explicit, standards-aware, local-first workflows.
- Human-data de-identification guidance is explicit, non-destructive by default, and provenance-aware.
- Required validation commands pass and required milestone artifacts exist.

## Required Validation Commands
- `python scripts/generate_catalog.py`
- `python scripts/validate_scaffold.py`
- `python -m pytest -q`
- `python clawneuro.py list`

## Required Artifacts
- Reviewable `SKILL.md` contracts and implementation entrypoints for issues `0004` through `0008`
- Fix-oriented validation and provenance/report artifacts for BIDS, NWB, OpenNeuro, and DANDI workflows
- Demo instructions tied to public OpenNeuro and DANDI accessions without unpublished drafts

## Risks and Blockers
- External validators and archive clients may differ across local environments, so curated configuration and clear failure modes are required.
- Human-data workflows must not imply cloud upload or unsafe anonymization guarantees.
- Public archive examples must use pinned or freeze-ready accessions before future benchmark claims.

## Progress Log
- `2026-03-07`: Milestone file created and seeded from the ordered issue map. No in-scope issue completion is recorded yet.
- `2026-03-07`: Started issue `0004 — bids-validate` as the first active M02 implementation. The goal is a local-first BIDS gatekeeper that captures validator output, emits machine-readable metadata, and writes a fix-oriented report bundle.
- `2026-03-07`: Completed issue `0004 — bids-validate`. The repository now includes a local-first BIDS validation runner, fix-oriented report/provenance artifacts, dependency/CI wiring for PyBIDS plus the BIDS validator CLI, and focused tests for success, validation failure, and tooling/input failure paths.
- `2026-03-07`: Started issue `0005 — openneuro-fetch` as the next active M02 implementation. The goal is a reproducible OpenNeuro archive fetcher with deterministic local destinations, snapshot-aware provenance capture, and explicit network logging.
- `2026-03-07`: Completed issue `0005 — openneuro-fetch`. The repository now includes a curated OpenNeuro fetch runner, snapshot/commit/remote provenance artifacts, optional annex hydration through DataLad or git-annex, updated scientific contract/licensing docs, and focused tests for success, pinning, hydration, invalid input, missing tooling, and archive failure paths.
- `2026-03-07`: Started issue `0006 — deidentify-human-neuro` as the next active M02 implementation. The goal is a non-destructive, provenance-aware human-data de-identification lane with a narrow, reviewable support matrix around MNE-BIDS anonymization.
- `2026-03-07`: Completed issue `0006 — deidentify-human-neuro`. The repository now includes a curated de-identification runner for local BIDS roots, explicit unsupported-format and anatomical-landmark failure paths, privacy-aware report/provenance artifacts, focused tests for supported and blocked cases, and updated dependency/licensing/skill documentation.
- `2026-03-07`: Started issue `0007 — nwb-convert-validate` as the next active M02 implementation. The goal is a local-first NWB gatekeeper that validates existing NWB files, converts reviewed SpikeGLX folders through a curated NeuroConv config, and emits machine-readable schema and best-practice inspection artifacts.
- `2026-03-07`: Completed issue `0007 — nwb-convert-validate`. The repository now includes a deterministic NWB validation/conversion runner, a narrow reviewed SpikeGLX support matrix, structured PyNWB and NWB Inspector artifacts, focused tests for validation, conversion, config, tooling, and demo paths, and updated milestone/catalog/skill documentation.

## Current Status
Active. This is the current execution milestone for standards and archive gatekeepers. Issues `0004 — bids-validate`, `0005 — openneuro-fetch`, `0006 — deidentify-human-neuro`, and `0007 — nwb-convert-validate` are complete and reviewable, `0008 — dandi-fetch` is next, and the milestone remains open until issue `0008` and the remaining exit criteria are satisfied.

## Next Unresolved Issue
`0008 — dandi-fetch`

## Milestone-Specific Quality Gates
- BIDS and NWB remain the authoritative data structures; no custom alternative schema is introduced.
- Archive access stays explicit, reproducible, and compatible with local-first handling of protected human data.
- No skill in this milestone is labeled supported without benchmark coverage defined elsewhere.
