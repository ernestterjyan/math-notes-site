from __future__ import annotations

import html
import re
from collections import defaultdict
from pathlib import Path

from .diagnostics import Diagnostic, ExtractionResult, line_for_offset, validate_site_data
from .models import Chapter, Course, NoteItem, Section, SiteData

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
STRUCTURE_COMMANDS = {"mnCourse", "mnChapter", "mnSection"}
SUPPORTED_BEGIN_ENVIRONMENTS = set(SUPPORTED_ENVIRONMENTS) | ATTACHMENT_ENVIRONMENTS
ENVIRONMENT_NAMES = "|".join(re.escape(name) for name in SUPPORTED_BEGIN_ENVIRONMENTS)
TOKEN_RE = re.compile(r"\\begin\{(?P<begin_env>mn[A-Za-z]+)\}|\\(?P<command>mnCourse|mnChapter|mnSection)\{")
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


class MetadataParseError(ValueError):
    pass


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
            snippet = raw_metadata[index : index + 24].strip()
            raise MetadataParseError(f"Invalid metadata near `{snippet}`.")

        key = key_match.group(0)
        index += len(key)
        index = _skip_spaces(raw_metadata, index)
        if index >= length or raw_metadata[index] != "=":
            raise MetadataParseError(f"Expected `=` after metadata key `{key}`.")

        index += 1
        index = _skip_spaces(raw_metadata, index)
        value, index = _read_metadata_value(raw_metadata, index)

        if key in {"tags", "uses"}:
            metadata[key] = [part.strip() for part in value.split(",") if part.strip()]
        else:
            metadata[key] = value.strip()

    return metadata


def extract_site_data(path: Path) -> SiteData:
    return extract_site(path).site_data


def extract_site(path: Path, validate: bool = True) -> ExtractionResult:
    source = path.read_text(encoding="utf-8")
    return extract_structured_site(source, source_file=str(path), validate=validate)


def extract_structured_site_data(source: str, source_file: str | None = None) -> SiteData:
    return extract_structured_site(source, source_file=source_file).site_data


def extract_structured_site(source: str, source_file: str | None = None, validate: bool = True) -> ExtractionResult:
    courses: list[Course] = []
    current_course: Course | None = None
    current_chapter: Chapter | None = None
    current_section: Section | None = None
    state = ExtractionState(source_file=source_file)
    index = 0

    def ensure_course() -> Course:
        nonlocal current_course
        if current_course is None:
            current_course = Course(id="default", title="Notes", chapters=[])
            courses.append(current_course)
        return current_course

    def ensure_chapter() -> Chapter:
        nonlocal current_chapter
        course = ensure_course()
        if current_chapter is None:
            current_chapter = Chapter(id="main", title="Main", sections=[])
            course.chapters.append(current_chapter)
        return current_chapter

    def ensure_section() -> Section:
        nonlocal current_section
        chapter = ensure_chapter()
        if current_section is None:
            current_section = Section(id="main", title="Main", items=[])
            chapter.sections.append(current_section)
        return current_section

    while True:
        token = TOKEN_RE.search(source, index)
        if token is None:
            break

        line = line_for_offset(source, token.start())
        if token.group("command"):
            command = token.group("command")
            try:
                raw_metadata, index = read_balanced_group(source, token.end() - 1)
                metadata = parse_metadata(raw_metadata)
            except ValueError as exc:
                state.diagnostics.append(
                    Diagnostic(
                        level="error",
                        code="MNS010",
                        message=f"Invalid metadata for `{command}`: {exc}",
                        source_file=source_file,
                        line=line,
                    )
                )
                index = token.end()
                continue

            if command == "mnCourse":
                current_course = Course(
                    id=_metadata_id(metadata, "course", len(courses) + 1),
                    title=_metadata_title(metadata, "Course", len(courses) + 1),
                    chapters=[],
                )
                courses.append(current_course)
                current_chapter = None
                current_section = None
            elif command == "mnChapter":
                course = ensure_course()
                current_chapter = Chapter(
                    id=_metadata_id(metadata, "chapter", len(course.chapters) + 1),
                    title=_metadata_title(metadata, "Chapter", len(course.chapters) + 1),
                    number=_string_or_none(metadata.get("number")),
                    sections=[],
                )
                course.chapters.append(current_chapter)
                current_section = None
            elif command == "mnSection":
                chapter = ensure_chapter()
                current_section = Section(
                    id=_metadata_id(metadata, "section", len(chapter.sections) + 1),
                    title=_metadata_title(metadata, "Section", len(chapter.sections) + 1),
                    number=_string_or_none(metadata.get("number")),
                    items=[],
                )
                chapter.sections.append(current_section)
            continue

        env_name = token.group("begin_env")
        if env_name not in SUPPORTED_BEGIN_ENVIRONMENTS:
            state.diagnostics.append(
                Diagnostic(
                    level="warning",
                    code="MNS009",
                    message=f"Unsupported environment `{env_name}` skipped.",
                    source_file=source_file,
                    line=line,
                )
            )
            end_match = re.search(rf"\\end\{{{re.escape(env_name)}\}}", source[token.end() :])
            index = token.end() + end_match.end() if end_match else token.end()
            continue

        env_match = ENVIRONMENT_RE.match(source, token.start())
        if env_match is None:
            state.diagnostics.append(
                Diagnostic(
                    level="error",
                    code="MNS010",
                    message=f"Could not parse environment `{env_name}`; check metadata brackets and the matching end tag.",
                    source_file=source_file,
                    line=line,
                )
            )
            index = token.end()
            continue

        item = process_environment(env_match, state, line=line)
        if item is not None:
            ensure_section().items.append(item)
        index = env_match.end()

    if not courses:
        site_data = SiteData(
            courses=[
                Course(
                    id="default",
                    title="Notes",
                    chapters=[Chapter(id="main", title="Main", sections=[Section(id="main", title="Main", items=[])])],
                )
            ]
        )
    else:
        site_data = SiteData(courses=courses)

    diagnostics = list(state.diagnostics)
    if validate:
        diagnostics.extend(validate_site_data(site_data, source_file=source_file))
    return ExtractionResult(site_data=site_data, diagnostics=diagnostics)


def extract_items(source: str, source_file: str | None = None) -> list[NoteItem]:
    state = ExtractionState(source_file=source_file)
    items: list[NoteItem] = []
    for match in ENVIRONMENT_RE.finditer(source):
        line = line_for_offset(source, match.start())
        item = process_environment(match, state, line=line)
        if item is not None:
            items.append(item)
    return items


class ExtractionState:
    def __init__(self, source_file: str | None = None) -> None:
        self.source_file = source_file
        self.last_theorem_like: NoteItem | None = None
        self.last_exercise: NoteItem | None = None
        self.fallback_counts: defaultdict[str, int] = defaultdict(int)
        self.used_ids: set[str] = set()
        self.diagnostics: list[Diagnostic] = []


def process_environment(match: re.Match[str], state: ExtractionState, line: int | None = None) -> NoteItem | None:
    env = match.group("env")
    body = latex_to_html(match.group("body"))

    if env == "mnProof":
        if state.last_theorem_like is not None:
            state.last_theorem_like.proof = body
        else:
            state.diagnostics.append(
                Diagnostic(
                    level="warning",
                    code="MNS005",
                    message="Proof block has no preceding theorem, lemma, proposition, or corollary.",
                    source_file=state.source_file,
                    line=line,
                )
            )
        return None

    if env == "mnSolution":
        if state.last_exercise is not None:
            state.last_exercise.solution = body
        else:
            state.diagnostics.append(
                Diagnostic(
                    level="warning",
                    code="MNS006",
                    message="Solution block has no preceding exercise.",
                    source_file=state.source_file,
                    line=line,
                )
            )
        return None

    item_type = SUPPORTED_ENVIRONMENTS[env]
    try:
        metadata = parse_metadata(match.group("metadata"))
    except MetadataParseError as exc:
        state.diagnostics.append(
            Diagnostic(
                level="error",
                code="MNS010",
                message=f"Invalid metadata for `{env}`: {exc}",
                source_file=state.source_file,
                line=line,
            )
        )
        return None

    state.fallback_counts[item_type] += 1
    explicit_title = _string_or_none(metadata.get("title"))
    explicit_id = _string_or_none(metadata.get("id"))
    title = explicit_title or default_title(item_type, state.fallback_counts[item_type])
    auto_generated_id = not explicit_id
    item_id = explicit_id or slug_from_title(title) or f"{item_type}-{state.fallback_counts[item_type]}"
    if auto_generated_id:
        item_id = unique_id(item_id, state.used_ids)

    if auto_generated_id:
        state.diagnostics.append(
            Diagnostic(
                level="warning",
                code="MNS003",
                message=f"Auto-generated id `{item_id}`; consider adding an explicit id.",
                source_file=state.source_file,
                line=line,
                item_id=item_id,
            )
        )

    if not explicit_title:
        state.diagnostics.append(
            Diagnostic(
                level="warning",
                code="MNS007",
                message=f"Item `{item_id}` has no title; using `{title}`.",
                source_file=state.source_file,
                line=line,
                item_id=item_id,
            )
        )

    item = NoteItem(
        id=item_id,
        type=item_type,
        title=title,
        number=_string_or_none(metadata.get("number")),
        tags=_list_value(metadata.get("tags")),
        uses=_list_value(metadata.get("uses")),
        body=body,
        source_file=state.source_file,
    )
    state.used_ids.add(item.id)

    if item.type in THEOREM_LIKE_TYPES:
        state.last_theorem_like = item
    if item.type == "exercise":
        state.last_exercise = item

    return item


def read_balanced_group(source: str, open_brace_index: int) -> tuple[str, int]:
    if open_brace_index >= len(source) or source[open_brace_index] != "{":
        raise ValueError("Expected metadata group.")

    depth = 1
    index = open_brace_index + 1
    start = index
    while index < len(source) and depth > 0:
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
        index += 1

    if depth != 0:
        raise ValueError("Unclosed metadata group.")

    return source[start : index - 1], index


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


def _metadata_id(metadata: dict[str, str | list[str]], prefix: str, count: int) -> str:
    title = _string_or_none(metadata.get("title"))
    return _string_or_none(metadata.get("id")) or (slug_from_title(title) if title else "") or f"{prefix}-{count}"


def _metadata_title(metadata: dict[str, str | list[str]], prefix: str, count: int) -> str:
    return _string_or_none(metadata.get("title")) or f"{prefix} {count}"


def _skip_spaces(value: str, index: int) -> int:
    while index < len(value) and value[index].isspace():
        index += 1
    return index


def _skip_separators(value: str, index: int) -> int:
    while index < len(value) and (value[index].isspace() or value[index] == ","):
        index += 1
    return index


def _read_metadata_value(value: str, index: int) -> tuple[str, int]:
    if index >= len(value):
        raise MetadataParseError("Expected a metadata value.")

    if value[index] == "{":
        depth = 1
        index += 1
        start = index
        while index < len(value) and depth > 0:
            if value[index] == "{":
                depth += 1
            elif value[index] == "}":
                depth -= 1
            index += 1
        if depth != 0:
            raise MetadataParseError("Unclosed braced metadata value.")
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
    stripped = value.strip()
    return stripped or None
