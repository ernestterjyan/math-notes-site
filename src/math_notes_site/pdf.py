from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .models import SiteData


@dataclass(frozen=True)
class PdfAsset:
    source_path: Path
    relative_url: str
    course_id: str | None = None


def detect_pdf(input_path: Path, manual_pdf: Path | None = None, no_pdf: bool = False) -> PdfAsset | None:
    if no_pdf:
        return None

    if manual_pdf is not None:
        if not manual_pdf.exists() or not manual_pdf.is_file():
            raise ValueError(f"PDF file `{manual_pdf}` does not exist.")
        return PdfAsset(source_path=manual_pdf, relative_url=f"assets/pdfs/{manual_pdf.name}")

    if input_path.suffix.lower() != ".tex":
        return None

    candidate = input_path.with_suffix(".pdf")
    if candidate.exists() and candidate.is_file():
        return PdfAsset(source_path=candidate, relative_url=f"assets/pdfs/{candidate.name}")

    return None


def detect_pdf_assets(
    input_path: Path,
    site_data: SiteData,
    manual_pdf: Path | None = None,
    no_pdf: bool = False,
) -> list[PdfAsset]:
    if no_pdf:
        return []

    if manual_pdf is not None:
        asset = detect_pdf(input_path, manual_pdf=manual_pdf, no_pdf=False)
        return [asset] if asset is not None else []

    if input_path.is_file():
        asset = detect_pdf(input_path)
        return [asset] if asset is not None else []

    assets: list[PdfAsset] = []
    seen_courses: set[str] = set()
    for course in site_data.courses:
        if course.id in seen_courses:
            continue
        source_files = [
            item.source_file
            for chapter in course.chapters
            for section in chapter.sections
            for item in section.items
            if item.source_file
        ]
        for source_file in source_files:
            candidate = Path(source_file).with_suffix(".pdf")
            if candidate.exists() and candidate.is_file():
                assets.append(
                    PdfAsset(
                        source_path=candidate,
                        relative_url=f"assets/pdfs/{course.id}/{candidate.name}",
                        course_id=course.id,
                    )
                )
                seen_courses.add(course.id)
                break

    return assets


def copy_pdf_asset(pdf_asset: PdfAsset, output_dir: Path) -> str:
    destination = output_dir / pdf_asset.relative_url
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pdf_asset.source_path, destination)
    return pdf_asset.relative_url


def copy_pdf_assets(pdf_assets: list[PdfAsset], output_dir: Path) -> tuple[str | None, dict[str, str]]:
    global_pdf_url: str | None = None
    course_pdf_urls: dict[str, str] = {}
    for pdf_asset in pdf_assets:
        copied_url = copy_pdf_asset(pdf_asset, output_dir)
        if pdf_asset.course_id is None:
            global_pdf_url = copied_url
        else:
            course_pdf_urls[pdf_asset.course_id] = copied_url
    return global_pdf_url, course_pdf_urls
