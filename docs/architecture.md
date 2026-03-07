# Architecture

## Design objective

ClawNeuro should feel like serious research software from the first public commit.

That means the architecture optimizes for:

- standards compliance,
- explicit provenance,
- modularity,
- local-first execution,
- agent readability,
- benchmarkability.

## Core shape

```text
User / Agent
    │
    ▼
Neuro Orchestrator
(intent + structure detection + planning)
    │
    ├── BIDS gatekeepers
    │   ├── bids-validate
    │   ├── openneuro-fetch
    │   └── deidentify-human-neuro
    │
    ├── NWB gatekeepers
    │   ├── nwb-convert-validate
    │   └── dandi-fetch
    │
    └── Flagship pipelines
        ├── spike-pipeline
        ├── eegmeg-pipeline
        └── fmri-pipeline
                │
                ▼
Report assembler + provenance exporter
                │
                ▼
Publication-ready output bundle
```

## Intake logic

Before any analysis runs, the orchestrator should answer four questions:

1. Is the input a BIDS dataset, an NWB file, a public archive identifier, or raw data requiring conversion?
2. Does the input pass basic structural validation?
3. Is the data human and potentially identifying?
4. Which smallest correct skill should handle it?

## Standards stack

### Primary structure
- **BIDS** for neuroimaging and BIDS-compatible electrophysiology workflows
- **NWB** for neurophysiology

### Archive layer
- **OpenNeuro** for BIDS-native public datasets
- **DANDI** for NWB-native public datasets
- **Allen / AllenSDK** as a high-value public data source and compatibility target

### Metadata / provenance layer
- **openMINDS** for richer linked metadata where beneficial
- **NIDM** for neuroimaging provenance alignment where applicable
- **RO-Crate** for packaging the run as a portable research object

## Output contract

Every completed workflow should converge on the canonical report bundle defined in `docs/output-contract.md`.

Workflows may add skill-specific figures, tables, and provenance artifacts within that bundle, but should not redefine the top-level structure.

## What the orchestrator may do

- inspect files and dataset structure
- choose skills
- chain skills
- assemble narrative reports
- package outputs
- enforce output contract

## What the orchestrator may not do

- invent analysis results
- replace upstream numerical pipelines
- silently skip validation
- silently upload private data

## Backend philosophy

ClawNeuro should be a **thin and explicit layer** over mature tools.

Examples:

- BIDS validation: BIDS Validator + PyBIDS
- M/EEG/iEEG: MNE-BIDS, MNE-Python, MNE-BIDS-Pipeline
- fMRI: MRIQC, fMRIPrep / NiPreps, Nilearn
- NWB conversion/validation: NeuroConv, PyNWB, NWB Inspector
- Ephys: SpikeInterface

## Configuration philosophy

For heavy backends, expose curated configuration files rather than the full upstream CLI.
This improves:

- reviewability,
- interface stability,
- safety,
- reproducibility.

## Plugin boundaries

Copyleft or especially heavy toolchains should stay outside the permissive core when appropriate.
That means optional plugin repos or explicit external-executable integration for candidates such as:

- Suite2p
- CaImAn

## Benchmarking implications

The architecture is designed so each skill can be benchmarked independently and as part of orchestrated end-to-end workflows.
