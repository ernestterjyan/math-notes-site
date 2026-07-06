from pathlib import Path

from math_notes_site.models import SiteData


def test_mock_data_loads_into_site_data() -> None:
    path = Path("examples/topology/mock_data.json")

    site_data = SiteData.model_validate_json(path.read_text(encoding="utf-8"))

    assert len(site_data.courses) == 1
    assert site_data.courses[0].title == "Topology"
    assert site_data.courses[0].chapters[0].title == "Main"
    assert len(site_data.all_items()) >= 18
    assert any(item.id == "heine-borel" for item in site_data.all_items())
