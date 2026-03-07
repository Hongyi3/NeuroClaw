# Roadmap

## Phase 0 — Charter and skeleton

**Goal:** make the repository legible to humans, agents, and reviewers.

Deliverables:

- repository layout
- `AGENTS.md`, `llms.txt`, `CLAUDE.md`
- `templates/SKILL-TEMPLATE.md`
- `skills/catalog.json`
- `docs/` charter, architecture, benchmarks, licensing, release strategy
- simple CLI (`python clawneuro.py list`)
- CI that validates the scaffold

Exit criterion:

- a contributor or coding agent can understand the project without asking questions.

---

## Phase 1 — Standards and archive gatekeepers

**Goal:** make BIDS/NWB and public archive interactions first-class.

Deliverables:

- `bids-validate`
- `openneuro-fetch`
- `deidentify-human-neuro`
- `nwb-convert-validate`
- `dandi-fetch`

Exit criterion:

- local BIDS and NWB inputs can be validated and summarized,
- public OpenNeuro and DANDI data can be fetched reproducibly,
- human neuro data sharing path has a defined anonymization step.

---

## Phase 2 — First flagship pipeline

**Goal:** prove the model on one difficult, real neuroscience lane.

Deliverable:

- `spike-pipeline` using SpikeInterface-backed workflows

Exit criterion:

- one public extracellular ephys benchmark runs end-to-end and emits the full output contract.

---

## Phase 3 — Immediate next-wave pipelines

**Goal:** expand into the largest community standards ecosystem.

Deliverables:

- `eegmeg-pipeline`
- `fmri-pipeline`

Exit criterion:

- one public BIDS electrophysiology benchmark and one public BIDS fMRI benchmark run end-to-end with reports, QC, and rerun commands.

---

## Phase 4 — Benchmarking and public release

**Goal:** make the project academically credible.

Deliverables:

- benchmark harness
- nightly heavy tests
- benchmark dashboard / frozen release report
- release automation
- CITATION metadata and DOI minting path
- software paper scaffold

Exit criterion:

- every supported skill has smoke + gold benchmark coverage.

---

## Phase 5 — Plugin expansion

**Goal:** broaden scope without polluting the permissive core.

Candidates:

- `ophys-pipeline` (Suite2p / CaImAn plugin boundary)
- `atlas-pipeline` (BrainGlobe family)
- `hed-annotator`
- `publish-open-data`
- `openminds-enricher`

Exit criterion:

- plugins remain optional, well-documented, and legally isolated from the permissive core when necessary.
