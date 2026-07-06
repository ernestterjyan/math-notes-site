from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PdfAsset:
    source_path: Path
    relative_url: str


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


def copy_pdf_asset(pdf_asset: PdfAsset, output_dir: Path) -> str:
    destination_dir = output_dir / "assets" / "pdfs"
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / pdf_asset.source_path.name
    shutil.copyfile(pdf_asset.source_path, destination)
    return pdf_asset.relative_url
