# AGENTS.md

This file is the primary execution guide for AI coding agents contributing to ClawNeuro.

## Mission

Build ClawNeuro into a **standards-native, local-first, benchmarked neuroinformatics skill library**.

## Read before making any change

1. `README.md`
2. `START_HERE.md`
3. `docs/standards-charter.md`
4. `docs/architecture.md`
5. `docs/license-matrix.md`
6. `docs/issue-map.md`
7. the specific file in `issues/` you are implementing
8. the target skill's `SKILL.md`

## Hard rules

### 1. Never fabricate science
The LLM may route, explain, summarize, scaffold, and document.
It may **not** invent numerical outputs, QC values, preprocessing decisions, or benchmark results.

### 2. Standards beat invention
Use BIDS, NWB, OpenNeuro, DANDI, AllenSDK, openMINDS, NIDM, and RO-Crate where appropriate.
Do not invent a custom neuroscience data format or metadata schema when a community standard already exists.

### 3. Keep private data local
Assume local-first execution by default.
Network use is acceptable for public archives and public metadata, not for mandatory uploads of protected human data.

### 4. One job well
Each skill should do one focused thing and compose cleanly through the orchestrator.

### 5. SKILL.md is the scientific contract
For every skill:
- `SKILL.md` is the reviewable scientific artifact.
- supporting code is secondary.
- if code and `SKILL.md` disagree, fix the inconsistency immediately.

### 6. Curated configuration, not raw upstream CLIs
Heavy backends like fMRIPrep, MNE-BIDS-Pipeline, and spike sorters should be wrapped with curated config schemas.
Do not expose the full upstream parameter surface unless explicitly justified.

### 7. Benchmark before “supported”
A modality or pipeline is not “supported” until:
- it has at least one smoke benchmark,
- at least one gold benchmark,
- expected artifacts are documented,
- CI gates exist.

### 8. Respect licensing boundaries
Keep the core repository permissive.
Any GPL-backed workflow must remain an optional plugin or clearly isolated external dependency path unless the project's license is deliberately changed.

## Coding conventions

- Python 3.11+
- `pathlib` for paths
- no hardcoded absolute paths
- prefer standard library unless a dependency is justified
- keep interfaces stable
- type hints whenever practical
- small, reviewable commits and PRs

## Required checks after every substantial change

1. regenerate the skill catalog:
   `python scripts/generate_catalog.py`
2. validate the scaffold:
   `python scripts/validate_scaffold.py`
3. run tests:
   `python -m pytest -q`
4. verify skill discovery:
   `python clawneuro.py list`

## Git workflow

- After any completed substantive repo-tracked change, Codex must create a commit and push the current branch to the GitHub remote before ending the task.
- Keep each commit scoped to the completed change set; do not fold unrelated working tree changes into the push.
- If a push cannot be completed because the remote, authentication, or network is unavailable, Codex must report that failure clearly in its final response.

## Milestone execution rules

- Before any substantive work, read `milestones/CURRENT_MILESTONE.md`.
- Then read the active milestone file referenced there.
- Treat `milestones/CURRENT_MILESTONE.md` as the single source of truth for the current stage, current status, blockers, next unresolved issue, and milestone exit criteria.
- Do not ask the user for “next steps” when the milestone files already define them.
- Unless explicitly instructed otherwise, proceed to the next unresolved issue listed in the active milestone.
- At the end of every substantive work session, update both `milestones/CURRENT_MILESTONE.md` and the active milestone file.
- When the current milestone exit criteria are satisfied, advance immediately to the next milestone and update `milestones/CURRENT_MILESTONE.md` accordingly.
- Keep detailed progress, stage tracking, blockers, and issue sequencing in `milestones/` rather than expanding `AGENTS.md`.

## Change protocol

### For a new skill
- create `skills/<skill-name>/SKILL.md`
- add demo/output expectations
- add an issue spec or update an existing issue
- add benchmark entries if the skill is intended to be “supported”
- regenerate `skills/catalog.json`

### For a benchmark change
- update `benchmarks/manifest.yaml`
- record why the benchmark changed
- preserve version pinning or note the freeze plan

### For a licensing change
- update `docs/license-matrix.md`
- explain the impact on core vs plugin boundaries
- do not silently add copyleft entanglement to the core repo

## Pull request checklist

A good PR should answer:

- what problem it solves,
- which issue it closes,
- what scientific or engineering constraint it respects,
- what benchmarks or tests cover it,
- what documentation changed.

## Anti-patterns

Do not:

- write a “neuroscience chatbot” into the repo,
- bury methodology only in Python code,
- claim benchmark success without stored artifacts,
- add a new modality without a maintainer and benchmark plan,
- create a huge abstraction layer before concrete skills are working.

## Preferred implementation posture

Choose the most boring, reviewable solution that preserves scientific trust.
