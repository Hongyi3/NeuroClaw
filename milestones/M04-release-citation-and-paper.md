# M04 — Release, Citation, and Paper

Milestone ID: `M04`
Milestone Title: `Release, Citation, and Paper`

## Objective
Prepare ClawNeuro for an academically credible public release by hardening the release path, polishing citation metadata, and aligning the software paper scaffold with the benchmarked project story.

## Why This Milestone Matters Scientifically and Strategically
ClawNeuro's long-term value depends on being citable, reviewable, and narrow enough to trust. This milestone ensures the project can be released as serious research software with benchmark-backed claims, permissive-core licensing, and documentation that scientists and research software engineers can evaluate without reverse-engineering the repo.

## In-Scope Issues
- [ ] `0013 — release automation and software paper scaffold`
- [ ] Release hardening
- [ ] Citation polish
- [ ] Software paper readiness

## Out-of-Scope Work
- New analysis lanes or modality expansion
- New benchmark claims beyond release hardening for the already-defined scope
- Licensing changes that entangle the permissive core with copyleft dependencies

## Entry Criteria
- M03 flagship pipelines and benchmark gating work is complete and reviewable.
- Benchmark-backed workflow claims exist for the narrow release scope.

## Exit Criteria
- Issue `0013`, release hardening, citation polish, and software paper readiness are complete and reviewable.
- Release procedure is written, testable, and aligned with the benchmark suite.
- Citation metadata, archival instructions, and software paper materials match the project's actual benchmarked scope.
- Required validation commands pass and required milestone artifacts exist.

## Required Validation Commands
- `python scripts/generate_catalog.py`
- `python scripts/validate_scaffold.py`
- `python -m pytest -q`
- `python clawneuro.py list`

## Required Artifacts
- Reviewable release checklist and versioning guidance
- Updated citation metadata and DOI or archival instructions
- `paper/` scaffold and manuscript story aligned with the benchmarked release scope
- Release-facing benchmark summary suitable for notes or archival packaging

## Risks and Blockers
- Release materials can drift into overclaiming if they are not anchored to actual benchmark coverage.
- Citation and paper documents must match the benchmarked software story, not an aspirational roadmap.
- Permissive-core licensing boundaries must remain explicit during release hardening.

## Progress Log
- `2026-03-07`: Milestone file created from the ordered issue map. No in-scope issue completion is recorded yet.

## Current Status
Not started. This milestone remains queued behind flagship pipeline and benchmark completion.

## Next Unresolved Issue
`0013 — release automation and software paper scaffold`

## Milestone-Specific Quality Gates
- Public release claims stay narrow, benchmark-backed, and scientifically reviewable.
- Citation metadata, archival instructions, and manuscript text match the actual repository state and release scope.
- The permissive-core licensing posture remains explicit and intact.
