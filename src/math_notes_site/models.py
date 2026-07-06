from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, model_validator


class NoteItem(BaseModel):
    id: str
    type: str
    title: str
    number: str | None = None
    tags: list[str] = Field(default_factory=list)
    uses: list[str] = Field(default_factory=list)
    body: str
    proof: str | None = None
    solution: str | None = None
    source_file: str | None = None


class Section(BaseModel):
    id: str
    title: str
    number: str | None = None
    items: list[NoteItem] = Field(default_factory=list)


class Chapter(BaseModel):
    id: str
    title: str
    number: str | None = None
    sections: list[Section] = Field(default_factory=list)


class Course(BaseModel):
    id: str
    title: str
    chapters: list[Chapter]

    @model_validator(mode="before")
    @classmethod
    def convert_legacy_sections(cls, data: Any) -> Any:
        if isinstance(data, dict) and "chapters" not in data and "sections" in data:
            data = dict(data)
            data["chapters"] = [
                {
                    "id": "main",
                    "title": "Main",
                    "number": None,
                    "sections": data.pop("sections"),
                }
            ]
        return data


class SiteData(BaseModel):
    courses: list[Course]

    def all_items(self) -> list[NoteItem]:
        return [
            item
            for course in self.courses
            for chapter in course.chapters
            for section in chapter.sections
            for item in section.items
        ]
