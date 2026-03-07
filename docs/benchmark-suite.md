# Benchmark Suite

## Why benchmarks are central

ClawNeuro should be judged by **re-runnable public workflows**, not by screenshots or vague claims.

The benchmark suite is therefore part of the product.

## Benchmark tiers

### Smoke
Small, fast, structure-focused checks.
Purpose:
- validator health
- archive access
- output contract integrity
- CI sanity

### Gold
Representative public datasets used to support release claims.
Purpose:
- end-to-end workflow verification
- QC artifact generation
- expected figures/tables
- reproducibility bundle coverage

### Stretch
Heavier or optional workflows.
Purpose:
- nightly or pre-release stress testing
- plugin validation
- future modality expansion

## Core metrics

### Structural correctness
- BIDS validator status
- NWB Inspector issue counts / severities
- required metadata presence

### Reproducibility
- commands captured
- environment captured
- checksums captured
- artifact tree completeness
- rerun hash agreement where feasible

### Performance
- runtime
- peak memory
- disk footprint

### Scientific fidelity
Defined per-skill and per-benchmark, for example:
- expected QC plots exist
- expected table columns exist
- expected summary statistics are in range
- reference artifacts are regenerated without manual intervention

### Usability
- one-command demo path
- report completeness
- clear failure messages

## Release gating policy

A skill may be called **supported** only if it has:

- at least one smoke benchmark
- at least one gold benchmark
- a frozen expected artifact set
- CI or release-time automation that exercises it

## Benchmark freeze policy

When preparing a public release:

- pin exact dataset snapshots or versions
- record accessions, versions, hashes, and command lines
- do not benchmark against mutable drafts unless the release notes say so explicitly

## Cross-archive benchmark

A standout benchmark for ClawNeuro should be a paired cross-archive workflow:

- OpenNeuro `ds004798` for BIDS fMRI
- DANDI `000623` for NWB single-neuron / iEEG

This demonstrates the project's distinctive value:
**routing across BIDS and NWB resources while preserving provenance.**
