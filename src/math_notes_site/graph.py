from __future__ import annotations

from .models import SiteData


def mermaid_label(value: str) -> str:
    return value.replace('"', "'")


def build_dependency_graph(site_data: SiteData) -> str:
    items = {item.id: item for item in site_data.all_items()}
    lines = ["graph TD"]

    for item in items.values():
        label = mermaid_label(item.title)
        lines.append(f'    {item.id}["{label}"]')

    for item in items.values():
        for used_id in item.uses:
            lines.append(f"    {used_id} --> {item.id}")

    return "\n".join(lines)
