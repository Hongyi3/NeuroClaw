# Issue Map

This repository is designed for agent-assisted execution through small, reviewable issues.

## Ordered build queue

| Issue | Title | Depends on |
| --- | --- | --- |
| 0001 | repo skeleton and packaging | none |
| 0002 | universal output contract and provenance utilities | 0001 |
| 0003 | agent docs, catalog automation, scaffold validation | 0001 |
| 0004 | `bids-validate` | 0001, 0002, 0003 |
| 0005 | `openneuro-fetch` | 0001, 0002, 0003 |
| 0006 | `deidentify-human-neuro` | 0001, 0002, 0003 |
| 0007 | `nwb-convert-validate` | 0001, 0002, 0003 |
| 0008 | `dandi-fetch` | 0001, 0002, 0003, 0007 |
| 0009 | `spike-pipeline` | 0007, 0008 |
| 0010 | `eegmeg-pipeline` | 0004, 0005, 0006 |
| 0011 | `fmri-pipeline` | 0004, 0005, 0006 |
| 0012 | benchmark harness and release gating | 0004–0011 |
| 0013 | release automation and software paper scaffold | 0012 |

## Suggested PR strategy

- one issue per PR
- keep architecture changes separate from scientific backend changes
- require a benchmark plan before claiming support for a new lane

## Definition of progress

Progress is not measured by the number of files added.
It is measured by the number of workflows that become:

- standards-aware,
- benchmarked,
- reproducible,
- reviewable.
