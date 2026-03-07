# Issue 0001 — Repo skeleton and packaging

## Goal
Turn this scaffold into a minimally coherent Python/GitHub repository with stable top-level conventions.

## Deliverables
- finalize top-level file layout
- ensure `clawneuro.py` works for `list` and `show`
- keep `skills/catalog.json` generation reproducible
- make CI validate the scaffold

## Acceptance criteria
- `python clawneuro.py list` works
- `python scripts/generate_catalog.py` works
- `python scripts/validate_scaffold.py` passes
- `python -m pytest -q` passes

## Out of scope
- real scientific backends
- benchmark execution
