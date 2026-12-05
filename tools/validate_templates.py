#!/usr/bin/env python3
"""Validate local alert JSON templates against schema/alert.schema.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    print("This script needs the jsonschema package. Install it with:", file=sys.stderr)
    print("  pip install jsonschema", file=sys.stderr)
    raise SystemExit(2) from None

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA = ROOT / "schema" / "alert.schema.json"
DEFAULT_TEMPLATES = ROOT / "templates"


def load_schema(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        schema = json.load(handle)
    Draft202012Validator.check_schema(schema)
    return schema


def iter_template_files(folder: Path) -> list[Path]:
    return sorted(path for path in folder.glob("*.json") if path.is_file())


def validate_file(validator: Draft202012Validator, path: Path) -> list[str]:
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"{path.name}: not valid JSON ({exc})"]
    return [
        f"{path.name}: {error.message}"
        for error in sorted(validator.iter_errors(data), key=lambda item: list(item.path))
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    parser.add_argument("--templates", type=Path, default=DEFAULT_TEMPLATES)
    args = parser.parse_args(argv)

    if not args.schema.is_file():
        print(f"Schema not found: {args.schema}", file=sys.stderr)
        return 2
    if not args.templates.is_dir():
        print(f"Templates folder not found: {args.templates}", file=sys.stderr)
        return 2

    schema = load_schema(args.schema)
    validator = Draft202012Validator(schema)
    files = iter_template_files(args.templates)
    if not files:
        print(f"No JSON templates found in {args.templates}", file=sys.stderr)
        return 2

    errors: list[str] = []
    for path in files:
        errors.extend(validate_file(validator, path))

    if errors:
        print("Template validation failed:")
        for item in errors:
            print(f"  - {item}")
        return 1

    print(f"OK: {len(files)} template(s) valid against {args.schema.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
