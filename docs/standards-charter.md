# Standards Charter

## Core principle

ClawNeuro exists to accelerate adoption and execution of **community standards**, not to replace them.

## Mandatory standards and ecosystems

### 1. BIDS
Use for neuroimaging and BIDS-native human electrophysiology lanes.

### 2. NWB
Use for neurophysiology, especially extracellular electrophysiology and future optical physiology lanes.

### 3. OpenNeuro and DANDI
Treat public archive accession IDs as first-class inputs, not afterthoughts.

### 4. openMINDS
Use as a metadata enrichment layer where richer linked descriptions materially improve discoverability or publication packaging.

### 5. NIDM
Use where applicable for neuroimaging provenance / results representation.

### 6. RO-Crate
Use to package complete computational runs as portable research objects.

## Repository-level rules

- No custom alternative to BIDS or NWB.
- No claiming “support” for a modality without a benchmarked standards path.
- No private-cloud dependency for core workflows.
- No human-data publishing path without de-identification guidance.

## Version 1 supported scope

### Supported in version 1
- BIDS validation
- OpenNeuro fetching
- NWB conversion and inspection
- DANDI fetching
- extracellular ephys pipeline
- scaffolded M/EEG/iEEG and fMRI lanes

### Explicitly out of scope for version 1
- training new foundation models
- generalized cloud orchestration
- custom database backends
- broad wet-lab LIMS support
- every modality in neuroscience

## Planned version 1.x / plugin scope

- optical physiology plugin lane
- atlas / registration plugin lane
- HED-aware event annotation helpers
- archive publication helpers
- openMINDS enrichment exporters

## Archive policy

When public data are used in demos or benchmarks:

- pin snapshots or dataset versions whenever practical,
- record accession IDs and version information,
- avoid unpinned “latest” references in benchmark claims.

## Documentation policy

Every skill must make standards assumptions explicit:

- accepted input standard,
- required metadata,
- validation step,
- output format,
- benchmark coverage status.
