# Start Here

This repository is a **GitHub-ready prework scaffold** for building ClawNeuro with a coding agent such as Codex.

## Read order

1. `README.md`
2. `AGENTS.md`
3. `docs/standards-charter.md`
4. `docs/architecture.md`
5. `docs/skills-priority.md`
6. `docs/benchmark-suite.md`
7. `docs/issue-map.md`
8. the issue file you are implementing
9. the target skill's `SKILL.md`

## First seven work items

Follow these in order:

1. Issue 0001 — repo skeleton and packaging
2. Issue 0002 — output contract + provenance utilities
3. Issue 0003 — agent docs + catalog automation
4. Issue 0004 — `bids-validate`
5. Issue 0005 — `openneuro-fetch`
6. Issue 0006 — `deidentify-human-neuro`
7. Issue 0007 — `nwb-convert-validate`

Then:

8. Issue 0008 — `dandi-fetch`
9. Issue 0009 — `spike-pipeline`
10. Issue 0010 — `eegmeg-pipeline`
11. Issue 0011 — `fmri-pipeline`
12. Issue 0012 — benchmark harness
13. Issue 0013 — release and paper machinery

## Non-negotiable rules

- No fabricated science.
- No new custom neuroscience data format.
- No cloud requirement for private human data.
- No heavyweight upstream CLI exposure without a reviewed, curated config schema.
- No modality enters “supported” status without a benchmark entry and CI gate.

## Definition of done for version 1

Do **not** call this project v1.0 until an outside user can:

- validate a BIDS dataset and get a fix-oriented report,
- convert/inspect an NWB file and get a best-practices report,
- run at least one public NWB ephys benchmark end-to-end,
- reproduce every demo from exact repo commands,
- cite the repository cleanly from GitHub and a DOI-backed release.

## What Codex should optimize for

Optimize for:

- correctness over cleverness,
- reviewability over abstraction,
- stable interfaces over huge parameter surfaces,
- standards reuse over custom wrappers,
- benchmarked outputs over feature count.
