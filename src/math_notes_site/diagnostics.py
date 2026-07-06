from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel

from .models import SiteData


class Diagnostic(BaseModel):
    level: Literal["warning", "error"]
    code: str
    message: str
    source_file: str | None = None
    line: int | None = None
    item_id: str | None = None


@dataclass(frozen=True)
class ExtractionResult:
    site_data: SiteData
    diagnostics: list[Diagnostic]


def has_blocking_diagnostics(diagnostics: list[Diagnostic], strict: bool = False) -> bool:
    return any(diagnostic.level == "error" or (strict and diagnostic.level == "warning") for diagnostic in diagnostics)


def diagnostics_to_jsonable(diagnostics: list[Diagnostic]) -> list[dict[str, object]]:
    return [diagnostic.model_dump() for diagnostic in diagnostics]


def line_for_offset(source: str, offset: int | None) -> int | None:
    if offset is None:
        return None
    return source.count("\n", 0, offset) + 1


def strip_html(value: str) -> str:
    return re.sub(r"<[^>]+>", " ", value).strip()


def validate_site_data(site_data: SiteData, source_file: str | None = None) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    seen: dict[str, str] = {}
    all_ids = {item.id for item in site_data.all_items()}

    for item in site_data.all_items():
        if item.id in seen:
            diagnostics.append(
                Diagnostic(
                    level="error",
                    code="MNS001",
                    message=f"Duplicate id `{item.id}`.",
                    source_file=item.source_file or source_file,
                    item_id=item.id,
                )
            )
        else:
            seen[item.id] = item.id

        if not item.title.strip():
            diagnostics.append(
                Diagnostic(
                    level="warning",
                    code="MNS007",
                    message=f"Item `{item.id}` has no title.",
                    source_file=item.source_file or source_file,
                    item_id=item.id,
                )
            )

        if not strip_html(item.body):
            diagnostics.append(
                Diagnostic(
                    level="warning",
                    code="MNS008",
                    message=f"Item `{item.id}` has an empty body.",
                    source_file=item.source_file or source_file,
                    item_id=item.id,
                )
            )

        for dependency_id in item.uses:
            if dependency_id not in all_ids:
                diagnostics.append(
                    Diagnostic(
                        level="warning",
                        code="MNS004",
                        message=f"Broken dependency `{dependency_id}` used by `{item.id}`.",
                        source_file=item.source_file or source_file,
                        item_id=item.id,
                    )
                )

    return diagnostics
