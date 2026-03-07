# Issue 0002 — Universal output contract and provenance utilities

## Goal
Define the reusable output tree that every skill should converge on.

## Deliverables
- central output contract documentation
- helper utilities for creating report directories
- provenance placeholders for commands, environment, checksums, and dataset manifest

## Acceptance criteria
- contract is documented once and referenced everywhere
- at least one helper function or utility exists to create the directory tree
- tests verify the tree shape

## Out of scope
- full RO-Crate implementation
- full NIDM exporter
