# Release Strategy

## Release philosophy

The release strategy should reinforce three things:

- software quality,
- academic citability,
- community trust.

## Sequence

### v0.1.0-alpha
Repository scaffold, governance, templates, issue map, catalog, benchmark manifest.

### v0.2.0-alpha
BIDS/NWB/OpenNeuro/DANDI gatekeepers implemented.

### v0.3.0-alpha
First flagship `spike-pipeline` benchmarked.

### v0.4.0-alpha
`eegmeg-pipeline` benchmarked.

### v0.5.0-alpha
`fmri-pipeline` benchmarked.

### v1.0.0
Benchmark-complete first public research release.

## Publication plan

### Software-first paper
Primary target:
- JOSS-style software paper once the repository meets documentation, testing, and research-use requirements.

### Methods / benchmark paper
After v1.0:
- a second paper or preprint focused on cross-modal, cross-archive reproducible neuroscience workflows.

## Citation and archival checklist

Before the first public release:

- maintain `CITATION.cff`
- enable GitHub → Zenodo archival
- tag semantic versions
- archive release artifacts
- include benchmark summary in release notes

## Release checklist

- benchmark suite passes for the release target
- changelog / release notes written
- citation metadata updated
- DOI archival path verified
- known limitations documented
- `paper/` scaffold updated if paper track is active

## What not to do

Do not announce a grand “all of neuroscience” release.
Release narrow, benchmarked, citable slices that demonstrate trustworthiness.
