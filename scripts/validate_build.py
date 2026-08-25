#!/usr/bin/env python3
"""Validate a generated project-specific fiction skill."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


REQUIRED_REFERENCES = {
    "canon-core.md",
    "characters.md",
    "timeline.md",
    "relationships.md",
    "style.md",
    "continuity.md",
    "conflicts.md",
    "conflicts.jsonl",
    "regression.md",
    "source-map.jsonl",
}
PLACEHOLDER_RE = re.compile(r"(?:\[TODO|\bTODO\b|PLACEHOLDER|\{\{[^}]+\}\}|<project-|example character)", re.I)
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def read_jsonl(path: Path, errors: list[str]) -> list[dict]:
    records: list[dict] = []
    if not path.exists():
        return records
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name}:{line_number}: invalid JSON: {exc}")
            continue
        if not isinstance(value, dict):
            errors.append(f"{path.name}:{line_number}: record must be an object")
            continue
        records.append(value)
    return records


def parse_frontmatter(text: str, errors: list[str]) -> dict[str, str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not match:
        errors.append("SKILL.md: missing YAML frontmatter")
        return {}
    values: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        values[key.strip()] = value.strip().strip('"\'')
    return values


def validate_links(path: Path, root: Path, errors: list[str]) -> None:
    text = path.read_text(encoding="utf-8")
    for target in LINK_RE.findall(text):
        clean = target.split("#", 1)[0].strip()
        if not clean or re.match(r"^[a-z]+://", clean, re.I):
            continue
        resolved = (path.parent / clean).resolve()
        try:
            resolved.relative_to(root.resolve())
        except ValueError:
            errors.append(f"{path.relative_to(root)}: link escapes skill: {target}")
            continue
        if not resolved.exists():
            errors.append(f"{path.relative_to(root)}: missing linked file: {target}")


def corpus_chunk_ids(corpus: Path | None, errors: list[str]) -> set[str]:
    if corpus is None:
        return set()
    manifest_path = corpus / "corpus-manifest.json"
    if not manifest_path.exists():
        errors.append(f"corpus manifest not found: {manifest_path}")
        return set()
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"invalid corpus manifest: {exc}")
        return set()
    return {item.get("chunk_id") for item in manifest.get("chunks", []) if item.get("chunk_id")}


def validate(skill: Path, corpus: Path | None, strict: bool) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    skill_file = skill / "SKILL.md"
    references = skill / "references"
    if not skill_file.exists():
        errors.append("missing SKILL.md")
        return {"valid": False, "errors": errors, "warnings": warnings}

    skill_text = skill_file.read_text(encoding="utf-8")
    frontmatter = parse_frontmatter(skill_text, errors)
    name = frontmatter.get("name", "")
    description = frontmatter.get("description", "")
    if not NAME_RE.fullmatch(name):
        errors.append("SKILL.md: name must use lowercase letters, digits, and hyphens")
    if len(description) < 40:
        errors.append("SKILL.md: description is missing or not discriminating")
    if PLACEHOLDER_RE.search(skill_text):
        errors.append("SKILL.md: unfinished placeholder found")

    if not references.is_dir():
        errors.append("missing references directory")
    else:
        present = {path.name for path in references.iterdir() if path.is_file()}
        for missing in sorted(REQUIRED_REFERENCES - present):
            errors.append(f"missing references/{missing}")

    markdown_files = [skill_file]
    if references.is_dir():
        markdown_files.extend(sorted(references.glob("*.md")))
    for path in markdown_files:
        text = path.read_text(encoding="utf-8")
        if len(text.strip()) < 80:
            errors.append(f"{path.relative_to(skill)}: file is effectively empty")
        if PLACEHOLDER_RE.search(text):
            errors.append(f"{path.relative_to(skill)}: unfinished placeholder found")
        validate_links(path, skill, errors)

    chunk_ids = corpus_chunk_ids(corpus, errors)
    source_records = read_jsonl(references / "source-map.jsonl", errors)
    claim_ids: set[str] = set()
    allowed_confidence = {"high", "medium", "low"}
    for index, record in enumerate(source_records, start=1):
        claim_id = record.get("claim_id")
        if not claim_id:
            errors.append(f"source-map.jsonl:{index}: missing claim_id")
        elif claim_id in claim_ids:
            errors.append(f"source-map.jsonl:{index}: duplicate claim_id {claim_id}")
        else:
            claim_ids.add(claim_id)
        if record.get("confidence") not in allowed_confidence:
            errors.append(f"source-map.jsonl:{index}: invalid confidence")
        sources = record.get("sources")
        if record.get("modality") != "inference" and not sources:
            errors.append(f"source-map.jsonl:{index}: evidence-backed claim has no sources")
        if chunk_ids:
            for source in sources or []:
                chunk_id = source.get("chunk_id") if isinstance(source, dict) else None
                if chunk_id not in chunk_ids:
                    errors.append(f"source-map.jsonl:{index}: unknown chunk_id {chunk_id!r}")

    conflict_records = read_jsonl(references / "conflicts.jsonl", errors)
    conflict_ids: set[str] = set()
    for index, record in enumerate(conflict_records, start=1):
        conflict_id = record.get("conflict_id")
        if not conflict_id:
            errors.append(f"conflicts.jsonl:{index}: missing conflict_id")
        elif conflict_id in conflict_ids:
            errors.append(f"conflicts.jsonl:{index}: duplicate conflict_id {conflict_id}")
        else:
            conflict_ids.add(conflict_id)
        unknown_claims = [item for item in record.get("claim_ids", []) if item not in claim_ids]
        if unknown_claims:
            errors.append(f"conflicts.jsonl:{index}: unknown claim IDs {unknown_claims}")
        if record.get("status") == "open" and record.get("severity") == "blocking":
            message = f"blocking conflict remains open: {conflict_id or index}"
            (errors if strict else warnings).append(message)

    if not source_records:
        errors.append("source-map.jsonl: no project-specific evidence records")
    regression = references / "regression.md"
    if regression.exists():
        case_count = len(re.findall(r"^##+\s+(?:T\d+|Case\b|案例)", regression.read_text(encoding="utf-8"), re.M | re.I))
        if case_count < 3:
            warnings.append("regression.md: fewer than three identifiable behavior cases")

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "claims": len(source_records),
        "conflicts": len(conflict_records),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill", help="Generated project-specific skill directory")
    parser.add_argument("--corpus", help="Corpus work directory containing corpus-manifest.json")
    parser.add_argument("--strict", action="store_true", help="Fail on open blocking conflicts")
    args = parser.parse_args()
    skill = Path(args.skill).expanduser().resolve()
    corpus = Path(args.corpus).expanduser().resolve() if args.corpus else None
    result = validate(skill, corpus, args.strict)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
