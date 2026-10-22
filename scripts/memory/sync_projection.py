#!/usr/bin/env python3
"""Build a fail-closed, one-way Basic Memory projection from Markdown truth."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import date
from pathlib import Path


ALLOWED_ROOTS = {"02_项目记忆", "03_主题记忆", "04_蒸馏卡片"}
NULL_VALUES = {"", "null", "none", "~"}


def parse_frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}

    metadata: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return metadata
        if line.startswith((" ", "\t")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip("'\"")
    return {}


def parse_iso_date(value: str) -> date | None:
    if value.lower() in NULL_VALUES:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def exclusion_reason(path: Path, source_root: Path, today: date) -> tuple[str | None, dict[str, str]]:
    relative = path.relative_to(source_root)
    if not relative.parts or relative.parts[0] not in ALLOWED_ROOTS:
        return "memory_layer_not_allowed", {}

    metadata = parse_frontmatter(path)
    required = {
        "schema_version",
        "id",
        "status",
        "source_ref",
        "evidence_status",
        "valid_from",
        "valid_until",
        "index_policy",
        "sensitivity",
    }
    if not required.issubset(metadata):
        return "metadata_incomplete", metadata
    if metadata["schema_version"] != "1":
        return "schema_version_not_1", metadata
    if metadata["status"] != "active":
        return "status_not_active", metadata
    if metadata["evidence_status"] != "confirmed":
        return "evidence_not_confirmed", metadata
    if metadata["index_policy"] != "default":
        return "index_policy_not_default", metadata
    if metadata["sensitivity"] != "normal":
        return "sensitivity_not_normal", metadata

    source_ref = Path(metadata["source_ref"]).expanduser()
    if not source_ref.is_absolute():
        source_ref = (path.parent / source_ref).resolve()
    if not source_ref.is_file():
        return "source_ref_missing", metadata

    valid_from = parse_iso_date(metadata["valid_from"])
    if valid_from is None:
        return "valid_from_invalid", metadata
    if valid_from > today:
        return "not_yet_valid", metadata

    valid_until_raw = metadata["valid_until"]
    if valid_until_raw.lower() not in NULL_VALUES:
        valid_until = parse_iso_date(valid_until_raw)
        if valid_until is None:
            return "valid_until_invalid", metadata
        if valid_until < today:
            return "expired", metadata

    metadata["source_ref"] = str(source_ref)
    return None, metadata


def ensure_safe_destination(source: Path, destination: Path) -> None:
    if destination == source or source in destination.parents:
        raise ValueError("destination must not equal or be inside source")
    if destination in source.parents:
        raise ValueError("destination must not contain source")
    if destination == Path(destination.anchor):
        raise ValueError("destination must not be a filesystem root")


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_projection(source: Path, destination: Path, manifest: Path, today: date) -> dict[str, object]:
    source = source.resolve()
    destination = destination.resolve()
    manifest = manifest.resolve()
    if not source.is_dir():
        raise ValueError(f"source is not a directory: {source}")
    ensure_safe_destination(source, destination)

    accepted: list[tuple[Path, Path, dict[str, str]]] = []
    seen_ids: set[str] = set()
    excluded: list[dict[str, str]] = []

    candidates = sorted(
        path
        for root_name in ALLOWED_ROOTS
        for path in (source / root_name).rglob("*.md")
        if (source / root_name).is_dir() and path.name.lower() != "readme.md"
    )
    for path in candidates:
        relative = path.relative_to(source)
        reason, metadata = exclusion_reason(path, source, today)
        if reason:
            excluded.append({"path": str(relative), "reason": reason})
            continue
        if metadata["id"] in seen_ids:
            raise ValueError(f"duplicate memory id: {metadata['id']}")
        seen_ids.add(metadata["id"])
        accepted.append((path, relative, metadata))

    eligible: list[dict[str, str]] = []
    staging = destination.with_name(f".{destination.name}.staging")
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    for path, relative, metadata in accepted:
        target = staging / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        eligible.append(
            {
                "id": metadata["id"],
                "path": str(relative),
                "source_ref": metadata["source_ref"],
                "sha256": file_sha256(path),
            }
        )

    if destination.exists():
        shutil.rmtree(destination)
    staging.replace(destination)

    report: dict[str, object] = {
        "generated_on": today.isoformat(),
        "source_root": str(source),
        "destination_root": str(destination),
        "eligible_count": len(eligible),
        "excluded_count": len(excluded),
        "eligible": eligible,
        "excluded": excluded,
    }
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    args = parser.parse_args(argv)

    try:
        report = build_projection(args.source, args.destination, args.manifest, args.today)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(
        json.dumps(
            {
                "eligible_count": report["eligible_count"],
                "excluded_count": report["excluded_count"],
                "manifest": str(args.manifest.resolve()),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
