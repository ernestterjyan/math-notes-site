# math-notes-site

`math-notes-site` is a static site generator for mathematical lecture notes written in LaTeX.

The long-term goal is to convert custom semantic LaTeX environments into a clean, searchable website with theorem pages, definitions, proofs, tags, dependency graphs, notation tables, exercises, and PDF links.

## MVP Goal

This first version does not parse arbitrary LaTeX. It renders a static website from structured JSON mock data.

Target command:

```bash
math-notes-site build examples/topology/mock_data.json --out site
```

The generated site includes:

- `index.html`
- item pages under `items/`
- tag index and tag pages under `tags/`
- `graph.html` with a Mermaid dependency graph
- `search.json` and a small browser search script
- copied static assets

## Installation

Install the project in editable mode with development dependencies:

```bash
pip install -e ".[dev]"
```

## Build The Example Site

```bash
math-notes-site build examples/topology/mock_data.json --out site
```

## Open Locally

Serve the generated static files:

```bash
python -m http.server --directory site 8000
```

Then visit:

```text
http://localhost:8000
```

## Development

Run tests with:

```bash
pytest
```

The LaTeX extractor is intentionally not implemented yet. The current data boundary is `SiteData` JSON.
