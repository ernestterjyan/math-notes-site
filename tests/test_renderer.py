import json
from pathlib import Path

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
