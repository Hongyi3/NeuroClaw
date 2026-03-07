# M01 — Foundation and Governance

Milestone ID: `M01`
Milestone Title: `Foundation and Governance`

## Objective
Establish the reviewable repository scaffold, governance rules, output contract, catalog automation, and baseline validation needed before any substantive neuroscience workflow work.

## Why This Milestone Matters Scientifically and Strategically
ClawNeuro cannot be standards-native, local-first, reproducibility-first, or reviewable by scientists and research software engineers without an explicit governance and scaffold layer. This milestone creates the boring, durable base that keeps later BIDS/NWB and benchmark work trustworthy instead of improvisational.

## In-Scope Issues
- [x] `0001 — repo skeleton and packaging`
- [x] `0002 — universal output contract and provenance utilities`
- [x] `0003 — agent docs, catalog automation, scaffold validation`

## Out-of-Scope Work
- Implementing substantive neuroscience analysis pipelines beyond scaffolds
- Claiming any modality is benchmarked or supported
- Release automation, citation polish, and software paper preparation

## Entry Criteria
- The repository exists as a ClawNeuro scaffold that can be organized into stable conventions.
- Core mission, standards posture, licensing posture, and issue ordering are documented.

## Exit Criteria
- Issues `0001` through `0003` are complete and reviewable.
- Core governance docs, the canonical output contract, skill catalog generation, scaffold validation, and baseline tests are present.
- Standard validation commands succeed in a supported environment.

## Required Validation Commands
- `python scripts/generate_catalog.py`
- `python scripts/validate_scaffold.py`
- `python -m pytest -q`
- `python clawneuro.py list`

## Required Artifacts
- Reviewable governance docs including `AGENTS.md`, `README.md`, `START_HERE.md`, and core `docs/` files
- Deterministic `skills/catalog.json`
- Reusable output-contract helper plus associated tests
- CI workflow for scaffold validation

## Risks and Blockers
- Local environments may expose `python3` instead of `python`; repository commands remain documented with `python` and should run in a supported environment or equivalent shim.
- Foundation work must remain thin and reviewable rather than drifting into unbenchmarked pipeline implementation.

## Progress Log
- `2026-03-07`: Completion of issues `0001` through `0003` was inferred from the current repository state during milestone-system installation. This records observable scaffold and governance presence, not a reconstructed historical session log.

## Current Status
Completed. The foundation and governance scaffold is observably present and sufficient to advance to M02.

## Next Unresolved Issue
`None in this milestone; advance to M02`

## Milestone-Specific Quality Gates
- Governance documents are explicit enough for scientists and research software engineers to review without hidden context.
- The scaffold remains standards-native, local-first, reproducibility-first, benchmark-gated, and permissive-core.
- No scientific support claims are made without benchmark coverage.
