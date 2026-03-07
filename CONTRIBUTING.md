# Contributing to ClawNeuro

We welcome contributions from neuroscience, neuroinformatics, imaging, electrophysiology, research software engineering, and reproducibility communities.

## How to contribute

### 1. Pick one issue
Start with a single file in `issues/`.
One issue per PR is strongly preferred.

### 2. Read the local rules
Before changing code or docs, read:

- `AGENTS.md`
- `docs/standards-charter.md`
- `docs/license-matrix.md`
- the target skill's `SKILL.md`

### 3. Keep methodology explicit
If you add or change a skill, the methodology must live in `SKILL.md`, not only in implementation code.

### 4. Update the machine-readable index
If you modify any skill metadata:

```bash
python scripts/generate_catalog.py
```

### 5. Validate the scaffold

```bash
python scripts/validate_scaffold.py
python -m pytest -q
python clawneuro.py list
```

## Skill design rules

Every skill should include:

- YAML frontmatter
- Why This Exists
- Core Capabilities
- Input Formats
- Workflow
- CLI Reference
- Demo
- Output Structure
- Dependencies
- Safety
- Integration with Neuro Orchestrator
- Citations / upstream tools

## Review model

Core skills require two approvals whenever possible:

- one domain reviewer
- one software/reproducibility reviewer

## Good first contributions

- improve `SKILL.md` clarity
- add benchmark metadata
- refine config schemas
- add validator wrappers
- improve provenance exports
- add test fixtures and demo bundles

## Out of scope for drive-by PRs

Please do not land large architectural rewrites without discussion.
In particular, avoid:

- changing the core license casually,
- adding a new modality without a benchmark plan,
- replacing community-standard backends with custom implementations,
- introducing cloud-only assumptions.

## PR title style

Use concise, issue-oriented titles, for example:

- `feat: add bids-validate skill scaffold`
- `docs: define version 1 benchmark gates`
- `ci: validate skill catalog on pull requests`

## Questions

Open an issue and reference the relevant ADR or issue spec.
