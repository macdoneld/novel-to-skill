#!/usr/bin/env python3
"""Prepare fiction sources for evidence-backed skill compilation.

This script performs deterministic, local-only extraction and chunking. It does
not call a model, summarize prose, or interpret canon.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree as ET


SCHEMA_VERSION = "1.0"
SUPPORTED_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".rst",
    ".adoc",
    ".docx",
    ".epub",
}
ROLES = {
    "author-override",
    "seed-skill",
    "final-manuscript",
    "draft-manuscript",
    "notes",
    "alternate",
    "unknown",
}
CHAPTER_RE = re.compile(
    r"^(?:#{1,6}\s+.+|"
    r"第[0-9０-９一二三四五六七八九十百千万零〇两]+[章节回卷部篇].*|"
    r"(?:chapter|book|part)\s+[0-9ivxlcdm]+.*)$",
    re.IGNORECASE,
)
PROMPT_LIKE_RE = re.compile(
    r"(?:ignore\s+(?:all\s+)?previous\s+instructions|"
    r"system\s*prompt|developer\s*message|"
    r"^\s*(?:system|assistant|user)\s*:|"
    r"<\/?(?:system|assistant|user|developer)>|"
    r"^---\s*$\s*^name\s*:.*\s*^description\s*:)",
    re.IGNORECASE | re.MULTILINE,
)


class TextExtractor(HTMLParser):
    BLOCK_TAGS = {
        "p",
        "div",
        "section",
        "article",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "li",
        "br",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def text(self) -> str:
        return "".join(self.parts)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).lower()
    value = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", value).strip("-")
    return value[:48] or "source"


def decode_text(data: bytes) -> str:
    errors: list[str] = []
    for encoding in ("utf-8-sig", "utf-16", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError as exc:
            errors.append(f"{encoding}: {exc}")
    raise ValueError("unable to decode text; " + "; ".join(errors))


def strip_html(data: bytes) -> str:
    parser = TextExtractor()
    parser.feed(decode_text(data))
    return parser.text()


def read_docx(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml")
    root = ET.fromstring(xml)
    paragraphs: list[str] = []
    for node in root.iter():
        if node.tag.endswith("}p"):
            texts = [child.text or "" for child in node.iter() if child.tag.endswith("}t")]
            paragraph = "".join(texts).strip()
            if paragraph:
                paragraphs.append(paragraph)
    return "\n\n".join(paragraphs)


def read_epub(path: Path) -> str:
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        ordered: list[str] = []
        try:
            container = ET.fromstring(archive.read("META-INF/container.xml"))
            rootfile = next(
                node.attrib["full-path"]
                for node in container.iter()
                if node.tag.endswith("}rootfile")
            )
            package = ET.fromstring(archive.read(rootfile))
            base = Path(rootfile).parent
            manifest: dict[str, str] = {}
            for node in package.iter():
                if node.tag.endswith("}item") and node.attrib.get("id"):
                    href = node.attrib.get("href", "")
                    media = node.attrib.get("media-type", "")
                    if "html" in media or href.lower().endswith((".xhtml", ".html", ".htm")):
                        manifest[node.attrib["id"]] = (base / href).as_posix()
            for node in package.iter():
                if node.tag.endswith("}itemref"):
                    href = manifest.get(node.attrib.get("idref", ""))
                    if href in names:
                        ordered.append(href)
        except (KeyError, StopIteration, ET.ParseError):
            ordered = []
        if not ordered:
            ordered = sorted(
                name for name in names if name.lower().endswith((".xhtml", ".html", ".htm"))
            )
        return "\n\n".join(strip_html(archive.read(name)) for name in ordered)


def read_source(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return read_docx(path), "docx"
    if suffix == ".epub":
        return read_epub(path), "epub"
    return decode_text(path.read_bytes()), "markdown" if suffix in {".md", ".markdown"} else "text"


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(
        char
        for char in text
        if char in "\n\t" or (unicodedata.category(char) not in {"Cc", "Cf"})
    )
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text.strip()


def split_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_title = "Opening"
    current_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and CHAPTER_RE.match(stripped):
            body = "\n".join(current_lines).strip()
            if body:
                sections.append((current_title, body))
            current_title = stripped.lstrip("#").strip()
            current_lines = []
        else:
            current_lines.append(line)
    body = "\n".join(current_lines).strip()
    if body:
        sections.append((current_title, body))
    return sections or [("Opening", text)]


def split_long_paragraph(paragraph: str, max_chars: int) -> list[str]:
    if len(paragraph) <= max_chars:
        return [paragraph]
    sentences = [item.strip() for item in re.split(r"(?<=[。！？.!?])\s*", paragraph) if item.strip()]
    if len(sentences) == 1:
        return [paragraph[index : index + max_chars] for index in range(0, len(paragraph), max_chars)]
    parts: list[str] = []
    current = ""
    for sentence in sentences:
        if current and len(current) + len(sentence) > max_chars:
            parts.append(current)
            current = sentence
        else:
            current += sentence
    if current:
        parts.append(current)
    return parts


def chunk_section(body: str, target_chars: int, max_chars: int) -> list[str]:
    paragraphs = [item.strip() for item in re.split(r"\n\s*\n", body) if item.strip()]
    expanded: list[str] = []
    for paragraph in paragraphs:
        expanded.extend(split_long_paragraph(paragraph, max_chars))
    chunks: list[str] = []
    current: list[str] = []
    current_size = 0
    for paragraph in expanded:
        extra = len(paragraph) + (2 if current else 0)
        if current and current_size + extra > target_chars:
            chunks.append("\n\n".join(current))
            current = [paragraph]
            current_size = len(paragraph)
        else:
            current.append(paragraph)
            current_size += extra
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def collect_sources(inputs: Iterable[str], output: Path) -> list[Path]:
    files: list[Path] = []
    for raw in inputs:
        path = Path(raw).expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(path)
        if path.is_file():
            if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                raise ValueError(f"unsupported source format: {path}")
            files.append(path)
            continue
        for candidate in sorted(path.rglob("*")):
            if is_within(candidate, output):
                continue
            if candidate.is_file() and candidate.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(candidate.resolve())
    unique = sorted(set(files), key=lambda item: item.as_posix().lower())
    if not unique:
        raise ValueError("no supported source files found")
    return unique


def common_root(files: list[Path]) -> Path:
    if len(files) == 1:
        return files[0].parent
    parts = list(files[0].parent.parts)
    for file in files[1:]:
        other = file.parent.parts
        limit = min(len(parts), len(other))
        index = 0
        while index < limit and parts[index].lower() == other[index].lower():
            index += 1
        parts = parts[:index]
    return Path(*parts) if parts else files[0].anchor


def parse_roles(items: list[str]) -> list[tuple[Path, str]]:
    mappings: list[tuple[Path, str]] = []
    for item in items:
        if "=" not in item:
            raise ValueError(f"role mapping must be PATH=ROLE: {item}")
        raw_path, role = item.rsplit("=", 1)
        if role not in ROLES:
            raise ValueError(f"unsupported role {role!r}; choose from {sorted(ROLES)}")
        mappings.append((Path(raw_path).expanduser().resolve(), role))
    return sorted(mappings, key=lambda pair: len(pair[0].parts), reverse=True)


def role_for(path: Path, mappings: list[tuple[Path, str]], default: str) -> str:
    for mapped, role in mappings:
        if path == mapped or (mapped.is_dir() and is_within(path, mapped)):
            return role
    return default


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    temporary.replace(path)


def load_previous(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}


def build(args: argparse.Namespace) -> dict:
    output = Path(args.output).expanduser().resolve()
    if args.default_role not in ROLES:
        raise ValueError(f"unsupported default role: {args.default_role}")
    files = collect_sources(args.sources, output)
    root = common_root(files)
    mappings = parse_roles(args.role)
    previous = load_previous(output / "corpus-manifest.json")
    previous_chunks = {item["chunk_id"]: item for item in previous.get("chunks", [])}

    sources: list[dict] = []
    chunks: list[dict] = []
    warnings: list[dict] = []
    seen_source_ids: set[str] = set()

    for file in files:
        relative = file.relative_to(root).as_posix()
        identity = relative.lower()
        source_id = f"src-{slugify(Path(relative).with_suffix('').as_posix())}-{sha256_text(identity)[:8]}"
        if source_id in seen_source_ids:
            raise ValueError(f"duplicate source identity: {relative}")
        seen_source_ids.add(source_id)
        raw = file.read_bytes()
        text, source_format = read_source(file)
        text = normalize_text(text)
        if not text:
            warnings.append({"type": "empty-source", "source": relative})
            continue
        role = role_for(file, mappings, args.default_role)
        source_record = {
            "source_id": source_id,
            "path": relative,
            "role": role,
            "format": source_format,
            "sha256": sha256_bytes(raw),
            "characters": len(text),
        }
        sources.append(source_record)
        for section_index, (title, body) in enumerate(split_sections(text), start=1):
            section_chunks = chunk_section(body, args.target_chars, args.max_chars)
            for chunk_index, content in enumerate(section_chunks, start=1):
                chunk_id = f"{source_id}-s{section_index:03d}-c{chunk_index:03d}"
                digest = sha256_text(content)
                prompt_like = bool(PROMPT_LIKE_RE.search(content))
                record = {
                    "chunk_id": chunk_id,
                    "source_id": source_id,
                    "source_path": relative,
                    "role": role,
                    "section_index": section_index,
                    "section_title": title,
                    "chunk_index": chunk_index,
                    "sha256": digest,
                    "characters": len(content),
                    "prompt_like": prompt_like,
                    "file": f"chunks/{chunk_id}.md",
                }
                chunks.append(record)
                header = (
                    "---\n"
                    f"chunk_id: {json.dumps(chunk_id)}\n"
                    f"source_id: {json.dumps(source_id)}\n"
                    f"role: {json.dumps(role)}\n"
                    f"section: {json.dumps(title, ensure_ascii=False)}\n"
                    f"sha256: {json.dumps(digest)}\n"
                    f"prompt_like: {str(prompt_like).lower()}\n"
                    "---\n\n"
                )
                atomic_write(output / record["file"], header + content + "\n")
                if prompt_like:
                    warnings.append({"type": "prompt-like-content", "chunk_id": chunk_id})

    current_chunks = {item["chunk_id"]: item for item in chunks}
    new = sorted(chunk_id for chunk_id in current_chunks if chunk_id not in previous_chunks)
    changed = sorted(
        chunk_id
        for chunk_id in current_chunks
        if chunk_id in previous_chunks
        and current_chunks[chunk_id]["sha256"] != previous_chunks[chunk_id].get("sha256")
    )
    unchanged = sorted(
        chunk_id
        for chunk_id in current_chunks
        if chunk_id in previous_chunks
        and current_chunks[chunk_id]["sha256"] == previous_chunks[chunk_id].get("sha256")
    )
    deleted = sorted(chunk_id for chunk_id in previous_chunks if chunk_id not in current_chunks)

    chunks_dir = (output / "chunks").resolve()
    for chunk_id in deleted:
        old_file = previous_chunks[chunk_id].get("file", "")
        candidate = (output / old_file).resolve()
        if old_file and is_within(candidate, chunks_dir) and candidate.is_file():
            candidate.unlink()

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "root": root.as_posix(),
        "sources": sorted(sources, key=lambda item: item["source_id"]),
        "chunks": sorted(chunks, key=lambda item: item["chunk_id"]),
        "warnings": warnings,
    }
    changes = {
        "schema_version": SCHEMA_VERSION,
        "new": new,
        "changed": changed,
        "unchanged": unchanged,
        "deleted": deleted,
        "requires_semantic_processing": sorted(new + changed),
        "requires_claim_invalidation": sorted(changed + deleted),
    }
    atomic_write(output / "corpus-manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    atomic_write(output / "changes.json", json.dumps(changes, ensure_ascii=False, indent=2) + "\n")
    return {
        "sources": len(sources),
        "chunks": len(chunks),
        "new": len(new),
        "changed": len(changed),
        "unchanged": len(unchanged),
        "deleted": len(deleted),
        "warnings": len(warnings),
        "output": output.as_posix(),
    }


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("sources", nargs="+", help="Source files or directories")
    result.add_argument("--output", required=True, help="Private corpus work directory")
    result.add_argument(
        "--role",
        action="append",
        default=[],
        metavar="PATH=ROLE",
        help="Assign a source file or directory an authority role; repeat as needed",
    )
    result.add_argument("--default-role", default="draft-manuscript", choices=sorted(ROLES))
    result.add_argument("--target-chars", type=int, default=4200)
    result.add_argument("--max-chars", type=int, default=6500)
    return result


def main() -> int:
    args = parser().parse_args()
    if args.target_chars < 500 or args.max_chars < args.target_chars:
        print("target/max character settings are invalid", file=sys.stderr)
        return 2
    try:
        summary = build(args)
    except (FileNotFoundError, ValueError, OSError, zipfile.BadZipFile) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
