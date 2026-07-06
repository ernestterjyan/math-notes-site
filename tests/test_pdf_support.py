from pathlib import Path

from typer.testing import CliRunner

from math_notes_site.cli import app
from math_notes_site.extractor import extract_site_data
from math_notes_site.pdf import detect_pdf
from math_notes_site.renderer import SiteRenderer


def write_minimal_tex(path: Path) -> None:
    path.write_text(
        r"""
        \begin{mnDefinition}[id=compact-space,title={Compact space}]
        Body.
        \end{mnDefinition}
        """,
        encoding="utf-8",
    )


def test_auto_detects_pdf_for_tex_input(tmp_path: Path) -> None:
    tex_path = tmp_path / "notes.tex"
    pdf_path = tmp_path / "notes.pdf"
    write_minimal_tex(tex_path)
    pdf_path.write_bytes(b"%PDF-1.4\n")

    pdf_asset = detect_pdf(tex_path)

    assert pdf_asset is not None
    assert pdf_asset.source_path == pdf_path
    assert pdf_asset.relative_url == "assets/pdfs/notes.pdf"


def test_cli_copies_auto_detected_pdf(tmp_path: Path) -> None:
    tex_path = tmp_path / "notes.tex"
    pdf_path = tmp_path / "notes.pdf"
    out = tmp_path / "site"
    write_minimal_tex(tex_path)
    pdf_path.write_bytes(b"%PDF-1.4\n")
    runner = CliRunner()

    result = runner.invoke(app, ["build", str(tex_path), "--out", str(out)])

    assert result.exit_code == 0, result.output
    assert (out / "assets" / "pdfs" / "notes.pdf").exists()


def test_manual_pdf_option_copies_pdf(tmp_path: Path) -> None:
    tex_path = tmp_path / "notes.tex"
    pdf_path = tmp_path / "manual.pdf"
    out = tmp_path / "site"
    write_minimal_tex(tex_path)
    pdf_path.write_bytes(b"%PDF-1.4\n")
    runner = CliRunner()

    result = runner.invoke(app, ["build", str(tex_path), "--out", str(out), "--pdf", str(pdf_path)])

    assert result.exit_code == 0, result.output
    assert (out / "assets" / "pdfs" / "manual.pdf").exists()


def test_no_pdf_disables_copying(tmp_path: Path) -> None:
    tex_path = tmp_path / "notes.tex"
    pdf_path = tmp_path / "notes.pdf"
    out = tmp_path / "site"
    write_minimal_tex(tex_path)
    pdf_path.write_bytes(b"%PDF-1.4\n")
    runner = CliRunner()

    result = runner.invoke(app, ["build", str(tex_path), "--out", str(out), "--no-pdf"])

    assert result.exit_code == 0, result.output
    assert not (out / "assets" / "pdfs" / "notes.pdf").exists()


def test_missing_manual_pdf_path_fails_clearly(tmp_path: Path) -> None:
    tex_path = tmp_path / "notes.tex"
    write_minimal_tex(tex_path)
    runner = CliRunner()

    result = runner.invoke(app, ["build", str(tex_path), "--out", str(tmp_path / "site"), "--pdf", str(tmp_path / "missing.pdf")])

    assert result.exit_code != 0
    assert "does not exist" in result.output


def test_item_page_contains_pdf_link_when_pdf_exists(tmp_path: Path) -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))
    pdf_path = tmp_path / "notes.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n")
    pdf_asset = detect_pdf(tmp_path / "notes.tex", manual_pdf=pdf_path)

    SiteRenderer().render(site_data, tmp_path / "site", pdf_asset=pdf_asset)

    html = (tmp_path / "site" / "items" / "heine-borel.html").read_text(encoding="utf-8")
    assert "../assets/pdfs/notes.pdf" in html
    assert "Open PDF" in html


def test_json_input_with_manual_pdf_links_pdf(tmp_path: Path) -> None:
    pdf_path = tmp_path / "notes.pdf"
    out = tmp_path / "site"
    pdf_path.write_bytes(b"%PDF-1.4\n")
    runner = CliRunner()

    result = runner.invoke(
        app,
        ["build", "examples/topology/mock_data.json", "--out", str(out), "--pdf", str(pdf_path)],
    )

    assert result.exit_code == 0, result.output
    assert (out / "assets" / "pdfs" / "notes.pdf").exists()
    assert "assets/pdfs/notes.pdf" in (out / "index.html").read_text(encoding="utf-8")
