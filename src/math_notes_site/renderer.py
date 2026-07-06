from __future__ import annotations

import json
import re
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any

from importlib import resources
from jinja2 import Environment, FileSystemLoader, select_autoescape

from .diagnostics import ExtractionResult, validate_site_data
from .extractor import extract_site
from .graph import build_dependency_graph
from .models import Chapter, Course, NoteItem, Section, SiteData
from .pdf import PdfAsset, copy_pdf_assets
from .search import build_search_entries


COLLECTIONS: dict[str, dict[str, object]] = {
    "theorems": {
        "title": "Theorems",
        "description": "Theorems, lemmas, propositions, and corollaries grouped by their place in the notes.",
        "types": {"theorem", "lemma", "proposition", "corollary"},
        "mode": "theorems",
    },
    "definitions": {
        "title": "Definitions",
        "description": "Definitions grouped by course, chapter, and section.",
        "types": {"definition"},
        "mode": "default",
    },
    "exercises": {
        "title": "Exercises",
        "description": "Exercises with solution availability shown when present.",
        "types": {"exercise"},
        "mode": "exercises",
    },
    "examples": {
        "title": "Examples",
        "description": "Examples collected from the notes.",
        "types": {"example"},
        "mode": "default",
    },
    "notation": {
        "title": "Notation",
        "description": "Notation entries used throughout the notes.",
        "types": {"notation"},
        "mode": "notation",
    },
}

def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def template_dir() -> Path:
    return project_root() / "templates"


def load_site_data(path: Path) -> SiteData:
    return SiteData.model_validate_json(path.read_text(encoding="utf-8"))


def item_url(item_id: str) -> str:
    return f"items/{item_id}.html"


def tag_url(tag: str) -> str:
    return f"tags/{tag}.html"


class SiteRenderer:
    def __init__(self, template_path: Path | None = None) -> None:
        self.template_path = template_path or template_dir()
        self.env = Environment(
            loader=FileSystemLoader(self.template_path),
            autoescape=select_autoescape(["html", "xml"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        self.env.filters["item_url"] = item_url
        self.env.filters["tag_url"] = tag_url

    def render(
        self,
        site_data: SiteData,
        output_dir: Path,
        source_path: Path | None = None,
        pdf_asset: PdfAsset | None = None,
        pdf_assets: list[PdfAsset] | None = None,
    ) -> None:
        self._prepare_output_dir(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "items").mkdir(exist_ok=True)
        (output_dir / "tags").mkdir(exist_ok=True)
        (output_dir / "assets").mkdir(exist_ok=True)
        for collection_slug in COLLECTIONS:
            (output_dir / collection_slug).mkdir(exist_ok=True)

        items = site_data.all_items()
        items_by_id = {item.id: item for item in items}
        item_locations = self._item_locations(site_data)
        tags = self._tags_for(items)
        all_pdf_assets = list(pdf_assets or [])
        if pdf_asset is not None:
            all_pdf_assets.append(pdf_asset)
        pdf_url, course_pdf_urls = copy_pdf_assets(all_pdf_assets, output_dir)
        base_context = self._base_context(site_data, items_by_id, tags, pdf_url, course_pdf_urls)

        self._render_template("index.html", output_dir / "index.html", base_context | {"items": items})

        for item in items:
            dependencies = [items_by_id[item_id] for item_id in item.uses if item_id in items_by_id]
            used_by = [candidate for candidate in items if item.id in candidate.uses]
            location = item_locations[item.id]
            section_items = [candidate for candidate in location["section"].items if candidate.id != item.id]
            self._render_template(
                "item.html",
                output_dir / "items" / f"{item.id}.html",
                base_context
                | {
                    "item": item,
                    "dependencies": dependencies,
                    "used_by": used_by,
                    "location": location,
                    "section_items": section_items,
                    "item_pdf_url": course_pdf_urls.get(location["course"].id, pdf_url),
                },
            )

        self._render_collections(site_data, output_dir, base_context)

        self._render_template("tags.html", output_dir / "tags" / "index.html", base_context | {"tags": tags})
        for tag, tag_items in tags.items():
            self._render_template(
                "tag.html",
                output_dir / "tags" / f"{tag}.html",
                base_context | {"tag": tag, "items": tag_items},
            )

        graph_definition = build_dependency_graph(site_data)
        self._render_template(
            "graph.html",
            output_dir / "graph.html",
            base_context | {"graph_definition": graph_definition},
        )

        search_entries = build_search_entries(site_data)
        (output_dir / "search.json").write_text(
            json.dumps(search_entries, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        data_json = site_data.model_dump_json(indent=2)
        if source_path:
            data_json = source_path.read_text(encoding="utf-8")
        (output_dir / "data.json").write_text(data_json, encoding="utf-8")
        self._copy_assets(output_dir / "assets")

    def _render_template(self, template_name: str, destination: Path, context: dict[str, Any]) -> None:
        template = self.env.get_template(template_name)
        destination.write_text(template.render(**context), encoding="utf-8")

    def _prepare_output_dir(self, output_dir: Path) -> None:
        generated_dirs = ["items", "tags", "assets", *COLLECTIONS.keys()]
        generated_files = ["index.html", "graph.html", "search.json", "data.json"]

        for name in generated_dirs:
            path = output_dir / name
            if path.is_symlink() or path.is_file():
                path.unlink()
            elif path.is_dir():
                shutil.rmtree(path)

        for name in generated_files:
            path = output_dir / name
            if path.exists() or path.is_symlink():
                path.unlink()

    def _base_context(
        self,
        site_data: SiteData,
        items_by_id: dict[str, NoteItem],
        tags: dict[str, list[NoteItem]],
        pdf_url: str | None = None,
        course_pdf_urls: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return {
            "site": site_data,
            "items_by_id": items_by_id,
            "tag_counts": {tag: len(items) for tag, items in tags.items()},
            "pdf_url": pdf_url,
            "course_pdf_urls": course_pdf_urls or {},
        }


    def _render_collections(self, site_data: SiteData, output_dir: Path, base_context: dict[str, Any]) -> None:
        for slug, config in COLLECTIONS.items():
            grouped_courses = self._collection_groups(site_data, config["types"])
            collection_items = [
                item
                for course in grouped_courses
                for chapter in course["chapters"]
                for section in chapter["sections"]
                for item in section["items"]
            ]
            self._render_template(
                "collection.html",
                output_dir / slug / "index.html",
                base_context
                | {
                    "asset_prefix": "../",
                    "nav_prefix": "../",
                    "collection_slug": slug,
                    "collection_title": config["title"],
                    "collection_description": config["description"],
                    "collection_mode": config["mode"],
                    "grouped_courses": grouped_courses,
                    "collection_count": len(collection_items),
                },
            )

    def _collection_groups(self, site_data: SiteData, item_types: object) -> list[dict[str, Any]]:
        type_set = set(item_types)
        grouped_courses: list[dict[str, Any]] = []
        for course in site_data.courses:
            grouped_chapters: list[dict[str, Any]] = []
            for chapter in course.chapters:
                grouped_sections: list[dict[str, Any]] = []
                for section in chapter.sections:
                    section_items = [item for item in section.items if item.type in type_set]
                    if section_items:
                        grouped_sections.append({"section": section, "items": section_items})
                if grouped_sections:
                    grouped_chapters.append({"chapter": chapter, "sections": grouped_sections})
            if grouped_chapters:
                grouped_courses.append({"course": course, "chapters": grouped_chapters})
        return grouped_courses

    def _item_locations(self, site_data: SiteData) -> dict[str, dict[str, Any]]:
        locations: dict[str, dict[str, Any]] = {}
        for course in site_data.courses:
            for chapter in course.chapters:
                for section in chapter.sections:
                    for item in section.items:
                        locations[item.id] = {
                            "course": course,
                            "chapter": chapter,
                            "section": section,
                        }
        return locations

    def _tags_for(self, items: list[NoteItem]) -> dict[str, list[NoteItem]]:
        tags: dict[str, list[NoteItem]] = defaultdict(list)
        for item in items:
            for tag in item.tags:
                tags[tag].append(item)
        return dict(sorted(tags.items(), key=lambda pair: pair[0]))

    def _copy_assets(self, destination: Path) -> None:
        asset_root = resources.files("math_notes_site").joinpath("assets")
        for asset_name in ("style.css", "search.js"):
            source = asset_root.joinpath(asset_name)
            with resources.as_file(source) as source_path:
                shutil.copyfile(source_path, destination / asset_name)


def load_input_result(path: Path) -> ExtractionResult:
    if path.is_dir():
        return load_directory_result(path)

    suffix = path.suffix.lower()
    if suffix == ".json":
        site_data = load_site_data(path)
        return ExtractionResult(site_data=site_data, diagnostics=validate_site_data(site_data, source_file=str(path)))
    if suffix == ".tex":
        return extract_site(path)
    raise ValueError("Unsupported input extension. Expected a .json file, .tex file, or directory.")


def discover_tex_files(path: Path) -> list[Path]:
    return sorted(candidate for candidate in path.rglob("*.tex") if candidate.is_file())


def load_directory_result(path: Path) -> ExtractionResult:
    tex_files = discover_tex_files(path)
    if not tex_files:
        raise ValueError(f"Directory `{path}` does not contain any .tex files.")

    merged_courses: dict[str, Course] = {}
    diagnostics = []
    for tex_file in tex_files:
        result = extract_site(tex_file, validate=False)
        diagnostics.extend(result.diagnostics)
        if not _has_course_command(tex_file):
            _infer_default_course(result.site_data, tex_file.parent)
        for course in result.site_data.courses:
            _merge_course(merged_courses, course)

    site_data = SiteData(courses=list(merged_courses.values()))
    diagnostics.extend(validate_site_data(site_data))
    return ExtractionResult(site_data=site_data, diagnostics=diagnostics)


def _has_course_command(path: Path) -> bool:
    return bool(re.search(r"\\mnCourse\s*\{", path.read_text(encoding="utf-8")))


def _infer_default_course(site_data: SiteData, directory: Path) -> None:
    inferred_id = _slug(directory.name)
    inferred_title = directory.name.replace("-", " ").replace("_", " ").title()
    for course in site_data.courses:
        if course.id == "default" and course.title == "Notes":
            course.id = inferred_id
            course.title = inferred_title


def _merge_course(merged_courses: dict[str, Course], incoming: Course) -> None:
    existing = merged_courses.get(incoming.id)
    if existing is None:
        merged_courses[incoming.id] = incoming
        return

    chapters_by_id = {chapter.id: chapter for chapter in existing.chapters}
    for incoming_chapter in incoming.chapters:
        existing_chapter = chapters_by_id.get(incoming_chapter.id)
        if existing_chapter is None:
            existing.chapters.append(incoming_chapter)
            chapters_by_id[incoming_chapter.id] = incoming_chapter
            continue

        sections_by_id = {section.id: section for section in existing_chapter.sections}
        for incoming_section in incoming_chapter.sections:
            existing_section = sections_by_id.get(incoming_section.id)
            if existing_section is None:
                existing_chapter.sections.append(incoming_section)
                sections_by_id[incoming_section.id] = incoming_section
            else:
                existing_section.items.extend(incoming_section.items)


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return re.sub(r"-+", "-", slug) or "course"


def load_input_data(path: Path) -> SiteData:
    return load_input_result(path).site_data


def build_site(
    input_path: Path,
    output_dir: Path,
    pdf_asset: PdfAsset | None = None,
    pdf_assets: list[PdfAsset] | None = None,
) -> list:
    result = load_input_result(input_path)
    source_path = input_path if input_path.is_file() and input_path.suffix.lower() == ".json" else None
    SiteRenderer().render(
        result.site_data,
        output_dir,
        source_path=source_path,
        pdf_asset=pdf_asset,
        pdf_assets=pdf_assets,
    )
    return result.diagnostics
