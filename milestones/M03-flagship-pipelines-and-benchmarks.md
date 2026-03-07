# M03 — Flagship Pipelines and Benchmarks

Milestone ID: `M03`
Milestone Title: `Flagship Pipelines and Benchmarks`

## Objective
Deliver the first flagship analysis lane, add the immediate next-wave BIDS pipelines, and connect them to benchmark gating so workflow claims are tied to reproducible public evidence.

## Why This Milestone Matters Scientifically and Strategically
This milestone turns ClawNeuro from a standards-and-archive scaffold into a benchmark-gated workflow library with real analytical value. It is where the project proves that standards-native, local-first orchestration can package trusted neuroscience tools into academically reviewable outputs without letting the LLM invent the science.

## In-Scope Issues
- [ ] `0009 — spike-pipeline`
- [ ] `0010 — eegmeg-pipeline`
- [ ] `0011 — fmri-pipeline`
- [ ] `0012 — benchmark harness and release gating`

## Out-of-Scope Work
- New modalities outside the issue queue
- Plugin expansion beyond the permissive-core roadmap
- Final release automation, citation polish, and software paper packaging beyond what issue `0012` requires

## Entry Criteria
- M02 standards and archive work is complete and reviewable.
- Public archive access and standards validation are available for pipeline intake.

## Exit Criteria
- Issues `0009` through `0012` are complete and reviewable.
- At least one flagship public benchmark runs end-to-end and emits the full output contract.
- Benchmark runner logic and expected artifact inventories make support labels machine-checkable.
- Required validation commands pass and required milestone artifacts exist.

## Required Validation Commands
- `python scripts/generate_catalog.py`
- `python scripts/validate_scaffold.py`
- `python -m pytest -q`
- `python clawneuro.py list`

## Required Artifacts
- Curated config schemas and reviewable `SKILL.md` contracts for the flagship pipeline lanes
- QC/report templates and reproducibility bundle expectations for spike, EEG/MEG/iEEG, and fMRI workflows
- Benchmark entries, expected artifact inventories, and release-gating summaries introduced by issue `0012`

## Risks and Blockers
- Heavy upstream backends can widen scope unless configuration remains curated and boring.
- Public benchmark datasets must stay pinned or freeze-ready to support reproducible claims.
- Pipeline lanes must not be labeled supported until benchmark coverage and quality gates actually exist.

## Progress Log
- `2026-03-07`: Milestone file created from the ordered issue map. No in-scope issue completion is recorded yet.

## Current Status
Not started. This milestone remains queued behind completion of the standards and archive layer.

## Next Unresolved Issue
`0009 — spike-pipeline`

## Milestone-Specific Quality Gates
- Every pipeline remains a thin, curated layer over trusted upstream tools rather than a custom scientific reimplementation.
- Benchmarks use public data, emit the canonical output contract, and freeze expected artifacts before support claims.
- Reviewable methodology stays in `SKILL.md`, with code and benchmarks serving the documented scientific contract.
