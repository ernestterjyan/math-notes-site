import json
from pathlib import Path

from math_notes_site.extractor import extract_site_data
from math_notes_site.graph import build_dependency_graph
from math_notes_site.renderer import SiteRenderer, load_site_data


def test_renderer_creates_index_html(tmp_path: Path) -> None:
    site_data = load_site_data(Path("examples/topology/mock_data.json"))

    SiteRenderer().render(site_data, tmp_path)

    assert (tmp_path / "index.html").exists()


def test_renderer_creates_item_page(tmp_path: Path) -> None:
    site_data = load_site_data(Path("examples/topology/mock_data.json"))

    SiteRenderer().render(site_data, tmp_path)

    item_page = tmp_path / "items" / "heine-borel.html"
    assert item_page.exists()
    assert "Heine-Borel Theorem" in item_page.read_text(encoding="utf-8")


def test_renderer_creates_search_json(tmp_path: Path) -> None:
    site_data = load_site_data(Path("examples/topology/mock_data.json"))

    SiteRenderer().render(site_data, tmp_path)

    search_json = tmp_path / "search.json"
    assert search_json.exists()
    entries = json.loads(search_json.read_text(encoding="utf-8"))
    assert any(entry["id"] == "bolzano-weierstrass" for entry in entries)
    assert {"id", "title", "type", "tags", "url", "text"} <= set(entries[0])


def test_graph_generation_includes_dependency_edges() -> None:
    site_data = load_site_data(Path("examples/topology/mock_data.json"))

    graph = build_dependency_graph(site_data)

    assert "bolzano-weierstrass --> heine-borel" in graph
    assert "closed-set --> heine-borel" in graph


def test_renderer_sidebar_includes_course_chapter_and_section_titles(tmp_path: Path) -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    SiteRenderer().render(site_data, tmp_path)

    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "Topology" in html
    assert "Topological Spaces" in html
    assert "Metric Preliminaries" in html
    assert "Euclidean Compactness" in html


def test_renderer_item_page_includes_breadcrumb(tmp_path: Path) -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    SiteRenderer().render(site_data, tmp_path)

    html = (tmp_path / "items" / "heine-borel.html").read_text(encoding="utf-8")
    assert "breadcrumb" in html
    assert "Topology" in html
    assert "2. Compactness" in html
    assert "2.2 Euclidean Compactness" in html
    assert "Heine--Borel Theorem" in html
    assert "In this section" in html


def test_renderer_creates_collection_pages(tmp_path: Path) -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    SiteRenderer().render(site_data, tmp_path)

    assert (tmp_path / "theorems" / "index.html").exists()
    assert (tmp_path / "definitions" / "index.html").exists()
    assert (tmp_path / "exercises" / "index.html").exists()
    assert (tmp_path / "examples" / "index.html").exists()
    assert (tmp_path / "notation" / "index.html").exists()


def test_theorem_collection_contains_heine_borel(tmp_path: Path) -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    SiteRenderer().render(site_data, tmp_path)

    html = (tmp_path / "theorems" / "index.html").read_text(encoding="utf-8")
    assert "Heine--Borel Theorem" in html
    assert "dependencies" in html


def test_definition_collection_contains_topology_definitions(tmp_path: Path) -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    SiteRenderer().render(site_data, tmp_path)

    html = (tmp_path / "definitions" / "index.html").read_text(encoding="utf-8")
    assert "Hausdorff space" in html
    assert "Compact space" in html


def test_exercise_collection_shows_solution_status(tmp_path: Path) -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    SiteRenderer().render(site_data, tmp_path)

    html = (tmp_path / "exercises" / "index.html").read_text(encoding="utf-8")
    assert "solution available" in html
    assert "no solution" in html


def test_navigation_contains_collection_links(tmp_path: Path) -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    SiteRenderer().render(site_data, tmp_path)

    html = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "theorems/index.html" in html
    assert "definitions/index.html" in html
    assert "exercises/index.html" in html
    assert "notation/index.html" in html
