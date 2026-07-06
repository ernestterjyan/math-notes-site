from __future__ import annotations

import html
import re
from collections import defaultdict
from pathlib import Path

from .models import Course, NoteItem, Section, SiteData

SUPPORTED_ENVIRONMENTS = {
    "mnDefinition": "definition",
    "mnTheorem": "theorem",
    "mnLemma": "lemma",
    "mnProposition": "proposition",
    "mnCorollary": "corollary",
    "mnExample": "example",
    "mnExercise": "exercise",
    "mnNotation": "notation",
}
THEOREM_LIKE_TYPES = {"theorem", "lemma", "proposition", "corollary"}
ATTACHMENT_ENVIRONMENTS = {"mnProof", "mnSolution"}
ENVIRONMENT_NAMES = "|".join(
    re.escape(name) for name in [*SUPPORTED_ENVIRONMENTS, *ATTACHMENT_ENVIRONMENTS]
)
ENVIRONMENT_RE = re.compile(
    rf"""
    \\begin\{{(?P<env>{ENVIRONMENT_NAMES})\}}
    \s*
    (?:\[(?P<metadata>.*?)\])?
    (?P<body>.*?)
    \\end\{{(?P=env)\}}
    """,
    re.DOTALL | re.VERBOSE,
)


def parse_metadata(raw_metadata: str | None) -> dict[str, str | list[str]]:
    if not raw_metadata:
        return {}

    metadata: dict[str, str | list[str]] = {}
    index = 0
    length = len(raw_metadata)

    while index < length:
        index = _skip_separators(raw_metadata, index)
        if index >= length:
            break

        key_match = re.match(r"[A-Za-z_][A-Za-z0-9_-]*", raw_metadata[index:])
        if not key_match:
            index += 1
            continue

        key = key_match.group(0)
        index += len(key)
        index = _skip_spaces(raw_metadata, index)
        if index >= length or raw_metadata[index] != "=":
            continue

        index += 1
        index = _skip_spaces(raw_metadata, index)
        value, index = _read_metadata_value(raw_metadata, index)

        if key in {"tags", "uses"}:
            metadata[key] = [part.strip() for part in value.split(",") if part.strip()]
        else:
            metadata[key] = value.strip()

    return metadata


def extract_site_data(path: Path) -> SiteData:
    source = path.read_text(encoding="utf-8")
    items = extract_items(source, source_file=str(path))
    return SiteData(
        courses=[
            Course(
                id="default",
                title="Notes",
                sections=[
                    Section(
                        id="main",
                        title="Main",
                        items=items,
                    )
                ],
            )
        ]
    )


def extract_items(source: str, source_file: str | None = None) -> list[NoteItem]:
    items: list[NoteItem] = []
    last_theorem_like: NoteItem | None = None
    last_exercise: NoteItem | None = None
    fallback_counts: defaultdict[str, int] = defaultdict(int)
    used_ids: set[str] = set()

    for match in ENVIRONMENT_RE.finditer(source):
        env = match.group("env")
        body = latex_to_html(match.group("body"))

        if env == "mnProof":
            if last_theorem_like is not None:
                last_theorem_like.proof = body
            continue

        if env == "mnSolution":
            if last_exercise is not None:
                last_exercise.solution = body
            continue

        item_type = SUPPORTED_ENVIRONMENTS[env]
        metadata = parse_metadata(match.group("metadata"))
        fallback_counts[item_type] += 1
        title = str(metadata.get("title") or default_title(item_type, fallback_counts[item_type]))
        item_id = str(metadata.get("id") or slug_from_title(title) or f"{item_type}-{fallback_counts[item_type]}")
        item_id = unique_id(item_id, used_ids)

        item = NoteItem(
            id=item_id,
            type=item_type,
            title=title,
            number=_string_or_none(metadata.get("number")),
            tags=_list_value(metadata.get("tags")),
            uses=_list_value(metadata.get("uses")),
            body=body,
            source_file=source_file,
        )
        items.append(item)
        used_ids.add(item.id)

        if item.type in THEOREM_LIKE_TYPES:
            last_theorem_like = item
        if item.type == "exercise":
            last_exercise = item

    return items


def latex_to_html(value: str) -> str:
    paragraphs = [paragraph.strip() for paragraph in re.split(r"\n\s*\n", value.strip()) if paragraph.strip()]
    if not paragraphs:
        return ""
    return "\n".join(f"<p>{html.escape(paragraph)}</p>" for paragraph in paragraphs)


def slug_from_title(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return re.sub(r"-+", "-", slug)


def default_title(item_type: str, count: int) -> str:
    return f"{item_type.title()} {count}"


def unique_id(candidate: str, used_ids: set[str]) -> str:
    if candidate not in used_ids:
        return candidate
    suffix = 2
    while f"{candidate}-{suffix}" in used_ids:
        suffix += 1
    return f"{candidate}-{suffix}"


def _skip_spaces(value: str, index: int) -> int:
    while index < len(value) and value[index].isspace():
        index += 1
    return index


def _skip_separators(value: str, index: int) -> int:
    while index < len(value) and (value[index].isspace() or value[index] == ","):
        index += 1
    return index


def _read_metadata_value(value: str, index: int) -> tuple[str, int]:
    if index < len(value) and value[index] == "{":
        depth = 1
        index += 1
        start = index
        while index < len(value) and depth > 0:
            if value[index] == "{":
                depth += 1
            elif value[index] == "}":
                depth -= 1
            index += 1
        return value[start : index - 1], index

    start = index
    while index < len(value) and value[index] != ",":
        index += 1
    return value[start:index], index


def _list_value(value: str | list[str] | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [part.strip() for part in value.split(",") if part.strip()]


def _string_or_none(value: str | list[str] | None) -> str | None:
    if value is None or isinstance(value, list):
        return None
    return value
