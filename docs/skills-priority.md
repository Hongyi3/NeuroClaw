# Skills Priority

This file defines the recommended implementation order.

## Tier A — build now

These are the first skills to build because they establish trust, standards alignment, and public-data usability.

### 1. neuro-orchestrator
Role:
- routing
- planning
- chain execution
- report assembly

Why first:
- every other skill depends on clear routing behavior.

### 2. bids-validate
Role:
- structural validation
- metadata summarization
- fix-oriented reporting

Why first:
- BIDS is the entry gate for neuroimaging and many human electrophysiology workflows.

### 3. openneuro-fetch
Role:
- reproducible dataset access
- accession resolution
- snapshot pinning support

Why first:
- public demos and benchmarks should start on standards-compliant public data.

### 4. deidentify-human-neuro
Role:
- anonymization / defacing workflow for human neuro data

Why first:
- this is a governance and publication requirement, not a late enhancement.

### 5. nwb-convert-validate
Role:
- raw/proprietary neurophysiology -> NWB conversion
- schema + best-practices validation

Why first:
- NWB is the foundation of the neurophysiology lane.

### 6. dandi-fetch
Role:
- reproducible access to DANDI dandisets and NWB assets

Why first:
- DANDI is the obvious public benchmark and demo archive for NWB workflows.

### 7. spike-pipeline
Role:
- the first flagship analysis skill

Why first:
- extracellular ephys is scientifically strong, NWB-native, and benchmarkable with public datasets.

## Tier B — build immediately after Tier A

### 8. eegmeg-pipeline
Role:
- BIDS-based EEG / MEG / iEEG preprocessing, QC, and report generation

### 9. fmri-pipeline
Role:
- MRIQC + fMRIPrep + Nilearn-driven fMRI preprocessing / first-level lane

## Tier C — plugin / expansion candidates

- ophys-pipeline
- atlas-pipeline
- hed-annotator
- publish-open-data
- openminds-enricher

## Why not start with everything

Because the strongest academic project is not the largest repo.
It is the one with the clearest quality bar, benchmark story, and standards discipline.
