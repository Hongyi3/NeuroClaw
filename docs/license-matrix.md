# License Matrix

The core repository should remain permissive unless there is a deliberate strategic decision to change it.

## Core stance

- **Core repo license:** MIT
- **Preferred direct dependencies in core:** MIT / BSD / Apache-2.0
- **Copyleft-heavy backends:** optional plugin or external-executable boundary

## Current planned dependency posture

| Tool / package | Intended role | License posture | Core or plugin? |
| --- | --- | --- | --- |
| BIDS Validator (`bids-validator-deno`) | BIDS structural validation CLI | permissive | core |
| OpenNeuro CLI | Public OpenNeuro archive fetch CLI | permissive external CLI | core |
| PyBIDS | query / summarize BIDS datasets | permissive | core |
| DataLad | Optional annex-aware dataset hydration helper | permissive optional helper | core / optional |
| git-annex | Optional low-level annex hydration fallback | copyleft external executable boundary | external executable |
| MNE-Python | EEG/MEG/iEEG analysis backend | permissive | core |
| MNE-BIDS | BIDS <-> MNE bridge | permissive | core |
| MNE-BIDS-Pipeline | BIDS electrophysiology pipeline | permissive | core |
| pydeface | Optional MRI defacing helper for manual/reviewed workflows | MIT wrapper with external FSL runtime expectations | external optional/manual |
| Nilearn | fMRI modeling / decoding / plotting | permissive | core |
| fMRIPrep | fMRI preprocessing | permissive | core |
| PyNWB | NWB read/write API | permissive | core |
| NeuroConv | NWB conversion | permissive | core |
| NWB Inspector | NWB best-practices inspection | permissive | core |
| SpikeInterface | spike sorting workflow layer | permissive | core |
| Suite2p | calcium imaging backend | copyleft | plugin / optional |
| CaImAn | calcium imaging backend | copyleft | plugin / optional |
| BrainGlobe tools | atlas / neuroanatomy tools | mostly permissive | plugin or later core review |

## Policy

If a new dependency would materially change redistribution obligations:

1. document it here,
2. explain the impact in the PR,
3. isolate it behind a plugin boundary when practical.

## Why this matters

A permissive core lowers friction for:
- academic reuse,
- institutional adoption,
- commercial-adjacent tooling,
- broad agent ecosystem integration.
