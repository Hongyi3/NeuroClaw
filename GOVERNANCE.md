# Governance

## Purpose

ClawNeuro is intended to become research infrastructure, not just a demo repository.
Governance therefore prioritizes:

- scientific trust,
- reproducibility,
- standards compliance,
- long-term maintainability.

## Roles

### Project lead
Owns overall direction, release decisions, and scope boundaries.

### Core maintainer
Owns cross-cutting architecture, CI, provenance, and contributor workflow.

### Modality maintainer
Each flagship lane should have a named maintainer:

- BIDS / archive intake
- M/EEG/iEEG
- fMRI
- NWB / ephys
- reproducibility / provenance

### Benchmark steward
Owns benchmark dataset freezing, acceptance thresholds, and regression review.

## Decision model

- lightweight day-to-day decisions happen in issues / PRs
- architectural choices should be recorded as ADRs under `docs/adr/`
- release-blocking disputes escalate to the project lead and the affected modality maintainer(s)

## Review gates

### Core skills
Require two approvals when practical:
- one domain review
- one software/reproducibility review

### Docs-only changes
One maintainer approval is generally enough unless they alter policy.

### Benchmark changes
Require explicit explanation of:
- why the benchmark changed,
- whether dataset pinning changed,
- whether expected outputs changed.

## Stability language

Use the following labels consistently:

- **scaffolded** — document exists, implementation not yet production-grade
- **experimental** — implementation exists but lacks full benchmark coverage
- **supported** — benchmarked, documented, and release-gated
- **deprecated** — retained for compatibility but no longer recommended

## Release authority

A release should only be cut when:

- the benchmark matrix for that release passes,
- citation metadata is updated,
- changelog/release notes are written,
- known limitations are documented.

## Community posture

ClawNeuro should align with the neuroscience standards ecosystem rather than compete with it.
The project should be a good citizen around BIDS, NWB, DANDI, OpenNeuro, INCF, and ReproNim communities.
