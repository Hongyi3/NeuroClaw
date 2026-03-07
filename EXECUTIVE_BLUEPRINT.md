# Executive Blueprint

## One-sentence positioning

ClawNeuro should be an **execution layer for trusted neuroscience standards and tools**, not a generic neuroscience chatbot.

## Core strategic decisions

1. Keep the best of ClawBio's operating model:
   - modular skills
   - `SKILL.md` as the primary artifact
   - thin orchestrator
   - local-first posture
   - reproducibility bundles
   - agent-facing repo docs

2. Make the project standards-native from day one:
   - BIDS for neuroimaging and BIDS-native electrophysiology lanes
   - NWB for neurophysiology
   - OpenNeuro and DANDI as first-class public archive targets

3. Use the LLM only for:
   - routing
   - configuration
   - explanation
   - report assembly
   - provenance packaging

4. Do not use the LLM for:
   - generating scientific results
   - replacing validated pipelines
   - inventing QC metrics
   - bypassing structural validation

## First release shape

### Build now
- neuro-orchestrator
- bids-validate
- openneuro-fetch
- deidentify-human-neuro
- nwb-convert-validate
- dandi-fetch
- spike-pipeline

### Build immediately after
- eegmeg-pipeline
- fmri-pipeline

## Why this sequence is strongest

- it starts with standards and archive trust,
- it proves the model on a serious NWB-native analysis lane,
- it leaves room for high-impact BIDS lanes without diluting the first public claim.

## Benchmark philosophy

A supported skill must have:
- one smoke benchmark,
- one gold benchmark,
- frozen expected artifacts,
- release-gated validation.

## Academic strategy

Version 1 should be narrow, benchmarked, and citable.
The first paper should be a software paper.
A second paper can focus on cross-archive, reproducible neuroscience workflows.

## Success condition

A stranger should be able to:
- run a public benchmark,
- inspect the exact methods from `SKILL.md`,
- reproduce the report bundle,
- cite the software cleanly.
