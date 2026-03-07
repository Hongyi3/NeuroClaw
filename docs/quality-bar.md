# Quality Bar

## Do not call it version 1 unless:

### Standards
- BIDS workflows validate cleanly or fail with actionable reports.
- NWB workflows validate cleanly or fail with actionable reports.

### Reproducibility
- every demo emits the full output contract
- commands and environments are captured
- checksums are written
- benchmark artifacts are frozen

### Public data proof
- at least one OpenNeuro benchmark is documented
- at least one DANDI benchmark is documented
- at least one flagship analysis lane is benchmarked end-to-end

### Reviewability
- every supported skill has a strong `SKILL.md`
- `skills/catalog.json` is current
- CI validates the scaffold and tests
- governance files exist and are in use

### Citation and release
- `CITATION.cff` is valid
- GitHub release workflow is ready
- DOI archival path is documented
- paper scaffold exists

## What version 1 should feel like

A reviewer, postdoc, or lab engineer should be able to say:

> “This is narrow, disciplined, reproducible, and worth adopting.”
