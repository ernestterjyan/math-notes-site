import shutil
import subprocess
from pathlib import Path

import pytest

from math_notes_site.extractor import extract_site_data


PACKAGE_PATH = Path("latex/mathnotessite.sty")
NOTES_PATH = Path("examples/topology/notes.tex")


def test_latex_package_defines_semantic_environments() -> None:
    package = PACKAGE_PATH.read_text(encoding="utf-8")

    for name in [
        "mnDefinition",
        "mnTheorem",
        "mnLemma",
        "mnProposition",
        "mnCorollary",
        "mnProof",
        "mnExample",
        "mnExercise",
        "mnSolution",
        "mnNotation",
    ]:
        assert name in package

    assert "\\mnCourse" in package
    assert "\\mnChapter" in package
    assert "\\mnSection" in package


def test_compileable_notes_tex_still_extracts_semantic_content() -> None:
    site_data = extract_site_data(NOTES_PATH)

    assert site_data.courses[0].id == "topology"
    assert any(item.id == "heine-borel" for item in site_data.all_items())
    assert any(item.type == "theorem" for item in site_data.all_items())


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="pdflatex is not installed")
def test_notes_tex_compiles_with_pdflatex(tmp_path: Path) -> None:
    output_dir = tmp_path / "pdf"
    output_dir.mkdir()

    result = subprocess.run(
        [
            "pdflatex",
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-output-directory",
            str(output_dir),
            "notes.tex",
        ],
        cwd=NOTES_PATH.parent,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout
    assert (output_dir / "notes.pdf").exists()
