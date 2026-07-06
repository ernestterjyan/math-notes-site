from __future__ import annotations

import re
from dataclasses import dataclass

from .models import NoteItem, SiteData


TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class SearchEntry:
    id: str
    title: str
    type: str
    tags: list[str]
    url: str
    text: str
    course: str
    section: str

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "title": self.title,
            "type": self.type,
            "tags": self.tags,
            "url": self.url,
            "text": self.text,
            "course": self.course,
            "section": self.section,
        }


def plain_text(value: str) -> str:
    without_tags = TAG_RE.sub(" ", value)
    return SPACE_RE.sub(" ", without_tags).strip()


def excerpt_for(item: NoteItem, limit: int = 220) -> str:
    text = plain_text(" ".join(part for part in [item.body, item.proof or "", item.solution or ""] if part))
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "..."


def build_search_entries(site_data: SiteData) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for course in site_data.courses:
        for chapter in course.chapters:
            for section in chapter.sections:
                for item in section.items:
                    entries.append(
                        SearchEntry(
                            id=item.id,
                            title=item.title,
                            type=item.type,
                            tags=item.tags,
                            url=f"items/{item.id}.html",
                            text=excerpt_for(item),
                            course=course.title,
                            section=section.title,
                        ).to_dict()
                    )
    return entries
