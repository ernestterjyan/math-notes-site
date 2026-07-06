import json
from pathlib import Path

from typer.testing import CliRunner

from math_notes_site.cli import app
from math_notes_site.renderer import SiteRenderer, discover_tex_files, load_input_result


def test_directory_tex_files_are_discovered() -> None:
    files = discover_tex_files(Path("examples/courses"))

    assert len(files) == 3
    assert all(path.name == "notes.tex" for path in files)


def test_directory_input_merges_multiple_courses() -> None:
    result = load_input_result(Path("examples/courses"))

    course_titles = {course.title for course in result.site_data.courses}
    assert {"Topology", "Complex Analysis", "Dynamical Systems"} <= course_titles
    assert result.diagnostics == []


def test_directory_sidebar_contains_multiple_course_titles(tmp_path: Path) -> None:
    result = load_input_result(Path("examples/courses"))

    SiteRenderer().render(result.site_data, tmp_path)

    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "Topology" in html
    assert "Complex Analysis" in html
    assert "Dynamical Systems" in html


def test_directory_search_json_includes_course_titles(tmp_path: Path) -> None:
    result = load_input_result(Path("examples/courses"))

    SiteRenderer().render(result.site_data, tmp_path)

    entries = json.loads((tmp_path / "search.json").read_text(encoding="utf-8"))
    assert any(entry["course"] == "Complex Analysis" for entry in entries)
    assert any(entry["section"] == "Stability" for entry in entries)


def test_directory_collection_pages_group_by_course(tmp_path: Path) -> None:
    result = load_input_result(Path("examples/courses"))

    SiteRenderer().render(result.site_data, tmp_path)

    html = (tmp_path / "theorems" / "index.html").read_text(encoding="utf-8")
    assert "Topology" in html
    assert "Complex Analysis" in html
    assert "Dynamical Systems" in html
    assert "Cauchy--Riemann equations" in html


def test_duplicate_item_ids_across_courses_produce_error(tmp_path: Path) -> None:
    for course_id in ["first", "second"]:
        course_dir = tmp_path / course_id
        course_dir.mkdir()
        course_dir.joinpath("notes.tex").write_text(
            rf"""
            \mnCourse{{id={course_id},title={{{course_id.title()}}}}}
            \mnChapter{{id={course_id}-chapter,title={{Chapter}}}}
            \mnSection{{id={course_id}-section,title={{Section}}}}
            \begin{{mnDefinition}}[id=shared-id,title={{Shared}}]
            Body.
            \end{{mnDefinition}}
            """,
            encoding="utf-8",
        )

    result = load_input_result(tmp_path)

    assert any(diagnostic.code == "MNS001" and diagnostic.level == "error" for diagnostic in result.diagnostics)


def test_directory_build_command_works(tmp_path: Path) -> None:
    runner = CliRunner()

    result = runner.invoke(app, ["build", "examples/courses", "--out", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert (tmp_path / "index.html").exists()
    assert (tmp_path / "items" / "complex-holomorphic.html").exists()
    assert (tmp_path / "theorems" / "index.html").exists()
