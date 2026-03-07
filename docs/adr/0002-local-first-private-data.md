# ADR 0002 — Local-first for private data

## Status
Accepted

## Decision
Human and otherwise sensitive neuroscience data should be processed locally by default.

## Rationale
Neuroscience workflows often include protected metadata and potentially identifying images.
A local-first default reduces risk and matches the trust posture of ClawBio.

## Consequences
- public archive fetching is allowed
- private data upload must never be mandatory
- anonymization/defacing is a first-class workflow concern
