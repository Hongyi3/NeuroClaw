# ADR 0001 — Standards-native core

## Status
Accepted

## Decision
ClawNeuro will treat BIDS and NWB as the primary data standards for version 1.

## Rationale
The neuroscience ecosystem already has mature standards and toolchains.
A custom format would reduce trust, interoperability, and adoption.

## Consequences
- archive access should be OpenNeuro/DANDI aware
- skill interfaces should assume standards-native inputs where possible
- raw format support should flow toward conversion into standards, not bypass them
