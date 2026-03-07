from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_catalog_exists() -> None:
    assert (ROOT / "skills" / "catalog.json").exists()


def test_catalog_contains_core_skills() -> None:
    data = json.loads((ROOT / "skills" / "catalog.json").read_text(encoding="utf-8"))
    names = {skill["name"] for skill in data["skills"]}
    expected = {
        "neuro-orchestrator",
        "bids-validate",
        "openneuro-fetch",
        "deidentify-human-neuro",
        "nwb-convert-validate",
        "dandi-fetch",
        "spike-pipeline",
        "eegmeg-pipeline",
        "fmri-pipeline",
    }
    assert expected.issubset(names)
