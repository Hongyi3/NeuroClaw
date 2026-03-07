# Security Policy

## Scope

This project is built for neuroscience workflows that may include human data, protected metadata, and research artifacts that must not be uploaded or exposed carelessly.

## Security principles

- **Local-first by default**
- **No hardcoded credentials**
- **No mandatory cloud upload for private data**
- **Explicit logging of network actions**
- **Reproducibility without secret leakage**

## Sensitive data expectations

Contributors should assume that the following may be sensitive:

- participant identifiers
- acquisition dates
- DICOM header remnants
- facially identifiable MRI anatomy
- unpublished experimental metadata
- API keys / archive tokens

## Required practices

- never commit secrets
- never commit real protected data
- use demo or public benchmark data only
- prefer de-identified public datasets for examples
- log archive interactions but avoid leaking credentials or protected paths
- treat anonymization / defacing as a first-class workflow concern

## Reporting a vulnerability

Open a private security report if possible, or contact the project maintainer directly.
Do not publish exploit details before maintainers have had a chance to assess the issue.
