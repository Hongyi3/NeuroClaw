#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from bids_validate import run_from_args as run_bids_validate_from_args
from deidentify_human_neuro import run_from_args as run_deidentify_human_neuro_from_args
from nwb_convert_validate import run_from_args as run_nwb_convert_validate_from_args
from openneuro_fetch import run_from_args as run_openneuro_fetch_from_args
from output_contract import initialize_report_bundle

ROOT = Path(__file__).resolve().parent
CATALOG_PATH = ROOT / "skills" / "catalog.json"


def load_catalog() -> dict:
    if not CATALOG_PATH.exists():
        raise SystemExit(
            "skills/catalog.json is missing. Run `python scripts/generate_catalog.py` first."
        )
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def cmd_list(_: argparse.Namespace) -> int:
    catalog = load_catalog()
    skills = catalog.get("skills", [])
    print("Available ClawNeuro skills:")
    for skill in skills:
        print(f"- {skill['name']:<24} [{skill.get('status', 'unknown')}] {skill['description']}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    skills = {skill["name"]: skill for skill in catalog.get("skills", [])}
    skill = skills.get(args.skill)
    if not skill:
        print(f"Unknown skill: {args.skill}", file=sys.stderr)
        return 1
    print(json.dumps(skill, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    catalog = load_catalog()
    skills = {skill["name"]: skill for skill in catalog.get("skills", [])}
    skill = skills.get(args.skill)
    if not skill:
        print(f"Unknown skill: {args.skill}", file=sys.stderr)
        return 1
    if args.skill == "bids-validate":
        return run_bids_validate_from_args(args)
    if args.skill == "openneuro-fetch":
        return run_openneuro_fetch_from_args(args)
    if args.skill == "deidentify-human-neuro":
        return run_deidentify_human_neuro_from_args(args)
    if args.skill == "nwb-convert-validate":
        return run_nwb_convert_validate_from_args(args)
    print(f"Skill '{args.skill}' is scaffolded, not yet fully implemented.")
    print(f"Read: skills/{args.skill}/SKILL.md")
    if args.demo:
        print("Demo mode requested. Define the demo contract in the skill implementation issue.")
    if args.input:
        print(f"Input received: {args.input}")
    if args.output:
        output_dir = initialize_report_bundle(args.output)
        print(f"Initialized scaffold report bundle: {output_dir}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="ClawNeuro scaffold CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="list all skills")
    list_parser.set_defaults(func=cmd_list)

    show_parser = subparsers.add_parser("show", help="show a skill entry from the catalog")
    show_parser.add_argument("skill", help="skill name")
    show_parser.set_defaults(func=cmd_show)

    run_parser = subparsers.add_parser("run", help="run a ClawNeuro skill")
    run_parser.add_argument("skill", help="skill name")
    run_parser.add_argument("--input", help="input path or accession", default=None)
    run_parser.add_argument("--output", help="output directory", default=None)
    run_parser.add_argument("--demo", action="store_true", help="request demo mode")
    run_parser.add_argument(
        "--config",
        help="curated YAML or JSON configuration file for skills that require it",
        default=None,
    )
    run_parser.add_argument(
        "--destination",
        help="destination directory for archive fetch or derived dataset copy skills",
        default=None,
    )
    run_parser.add_argument(
        "--snapshot",
        help="published snapshot tag for archive fetch skills",
        default=None,
    )
    run_parser.add_argument(
        "--hydrate-annex",
        action="store_true",
        help="materialize annexed content after archive fetch when supported",
    )
    run_parser.set_defaults(func=cmd_run)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
