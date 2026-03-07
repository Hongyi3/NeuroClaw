# ADR 0003 — Permissive core, plugin boundary for copyleft backends

## Status
Accepted

## Decision
The core repository remains MIT-licensed and favors permissive dependencies.
Copyleft-heavy imaging backends should be integrated through optional plugin or external-executable boundaries when practical.

## Rationale
This preserves broad reusability and reduces legal ambiguity.

## Consequences
- Suite2p / CaImAn belong in later plugin lanes unless the licensing strategy changes
- dependency reviews must update `docs/license-matrix.md`
