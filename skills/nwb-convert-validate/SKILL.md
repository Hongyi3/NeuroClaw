---
name: nwb-convert-validate
description: Converts supported neurophysiology inputs to NWB and inspects schema
  and best-practice compliance.
version: 0.1.0
author: ClawNeuro Maintainers
license: MIT
tags:
- neuroscience
- nwb
- conversion
- validation
metadata:
  openclaw:
    requires:
      bins: []
      env: []
      config: []
    install:
    - python -m pip install pynwb nwbinspector "neuroconv[spikeglx]"
    trigger_keywords:
    - NWB
    - convert to NWB
    - inspect NWB
    - neuroconv
status: implemented
priority: tier-a
---

# nwb-convert-validate

## Why This Exists

The neurophysiology lane is only trustworthy if raw or proprietary data are converted into a community standard and inspected before analysis.

## Core Capabilities

1. Validate an existing local NWB file with PyNWB and NWB Inspector.
2. Convert a reviewed local SpikeGLX folder into NWB through a curated NeuroConv config.
3. Emit deterministic report, provenance, and machine-readable validation artifacts.

## Input Formats

| Format | Extension / pattern | Required fields | Notes |
| --- | --- | --- | --- |
| Existing NWB file | `.nwb` | local file path | validation-only mode |
| SpikeGLX folder | directory with `*.ap.meta`, `*.lf.meta`, or `*.nidq.meta` | local folder path plus curated config file | converted to NWB through `NeuroConv` |
| Other raw/native neurophysiology data | vendor-specific | none | explicitly unsupported in issue `0007` |

## Workflow

1. Identify whether the request is conversion or validation only.
2. Accept only a local `.nwb` file or a local SpikeGLX folder.
3. For SpikeGLX conversion, load a curated YAML or JSON config and resolve a deterministic output path.
4. Run conversion into NWB through `NeuroConv` only when the reviewed SpikeGLX path is selected.
5. Validate the resulting NWB file with `pynwb.validate(...)`.
6. Inspect the resulting NWB file with `nwbinspector.inspect_nwbfile(..., skip_validate=True)`.

## CLI Reference

```bash
python clawneuro.py run nwb-convert-validate --input <local-file.nwb> --output report/
python clawneuro.py run nwb-convert-validate --input <local-spikeglx-folder> --config config.yaml --output report/
python clawneuro.py run nwb-convert-validate --demo --output report/
```

Current implementation notes:
- `--input` must be either an existing local `.nwb` file or a local SpikeGLX folder.
- `--config` is required only for SpikeGLX conversion mode.
- supported `nwbfile` config fields are `session_description`, `identifier`, `session_start_time`, `session_id`, `lab`, and `institution`.
- supported `subject` config fields are `subject_id`, `sex`, `species`, `age`, `age__reference`, `description`, `genotype`, `weight`, `date_of_birth`, and `strain`.
- supported `conversion_options` fields are limited to `streams`.
- SpikeGLX conversion output defaults to `<report-parent>/nwb/<slugified-identifier>.nwb` and fails clearly if that deterministic path already exists.
- other raw acquisition formats remain intentionally unsupported in issue `0007` even if upstream tools support them.

## Demo

The current demo is documentation-only. It points to public DANDI accession `000623` as the reviewed public NWB example, but does not fetch data yet.

Until `dandi-fetch` lands in issue `0008`, materialize a published NWB asset locally by other reviewed means and rerun:

```bash
python clawneuro.py run nwb-convert-validate --input <local-file.nwb> --output report/
```

## Output Structure

This skill should emit the canonical report bundle defined in `docs/output-contract.md`.

Current implementation adds:
- `tables/nwb_convert_validate_summary.json`
- `provenance/nwb_convert_validate.json`

Any additional NWB validation summaries, inspector outputs, or conversion metadata should continue to live under `tables/`, `figures/`, or `provenance/` without changing the top-level contract.

## Dependencies

### Required
- PyNWB
- NWB Inspector
- NeuroConv with SpikeGLX support for raw conversion mode

### Optional
- NWB Widgets for future visual inspection helpers

## Safety

- local-first by default
- no fabricated numerical results
- no network access is required for the current implementation
- errors should be actionable, not vague
- unsupported raw formats fail explicitly instead of being partially converted
- deterministic output paths prevent silent NWB overwrites

## Integration with Neuro Orchestrator

- Gatekeeper before `spike-pipeline` and future `ophys-pipeline`.
- Often paired with `dandi-fetch` in future public workflows once issue `0008` is implemented.

## Citations / Upstream Tools

- NWB
- PyNWB
- NeuroConv
- NWB Inspector
