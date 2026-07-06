from __future__ import annotations

from pydantic import BaseModel, Field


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
    items: list[NoteItem]


class Course(BaseModel):
    id: str
    title: str
    sections: list[Section]


class SiteData(BaseModel):
    courses: list[Course]

    def all_items(self) -> list[NoteItem]:
        return [
            item
            for course in self.courses
            for section in course.sections
            for item in section.items
        ]
