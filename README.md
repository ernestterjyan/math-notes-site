# math-notes-site

`math-notes-site` is a static site generator for mathematical lecture notes written in LaTeX.

The long-term goal is to convert custom semantic LaTeX environments into a clean, searchable website with theorem pages, definitions, proofs, tags, dependency graphs, notation tables, exercises, and PDF links.

## MVP Goal

This first version does not parse arbitrary LaTeX. It renders a static website from structured JSON mock data or from the project's custom semantic LaTeX environments.

Target commands:

```bash
math-notes-site build examples/topology/mock_data.json --out site
math-notes-site build examples/topology/notes.tex --out site
math-notes-site build examples/courses --out site
```

The generated site includes:

- `index.html`
- item pages under `items/`
- collection pages for theorems, definitions, exercises, examples, and notation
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
# or
math-notes-site build examples/topology/notes.tex --out site
# or build multiple courses from a directory
math-notes-site build examples/courses --out site
```

For directory builds, `math-notes-site` recursively discovers `.tex` files, extracts each course, merges courses with the same `\mnCourse` id, and generates one global site with shared search, tags, dependency graph, and collection pages. If a TeX file has no `\mnCourse`, the course id and title are inferred from its parent folder name.

## LaTeX Package

The repository includes `latex/mathnotessite.sty`, which defines the same semantic commands and environments used by the extractor. This lets a notes file compile as a normal PDF and also build as a website.

Use it from a `.tex` file like this:

```tex
\documentclass{article}
\usepackage{../../latex/mathnotessite}

\begin{document}
\mnCourse{id=topology,title={Topology}}

\begin{mnTheorem}[
id=heine-borel,
title={Heine--Borel Theorem},
tags={compactness,Rn,closed,bounded},
uses={bolzano-weierstrass}
]
A subset $K \subset \mathbb{R}^n$ is compact iff it is closed and bounded.
\end{mnTheorem}
\end{document}
```

Compile the example PDF with:

```bash
cd examples/topology
pdflatex notes.tex
cd ../..
math-notes-site build examples/topology/notes.tex --out site
```

When the input is `notes.tex`, the builder automatically links `notes.pdf` if it exists next to the TeX file. The PDF is copied to `site/assets/pdfs/notes.pdf` and linked from the generated pages. For directory builds, PDFs are detected next to each discovered TeX file and copied under `site/assets/pdfs/<course-id>/`. You can also pass a PDF explicitly, or disable PDF handling:

```bash
math-notes-site build examples/topology/notes.tex --out site --pdf examples/topology/notes.pdf
math-notes-site build examples/topology/notes.tex --out site --no-pdf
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

## Diagnostics

The build command reports warnings and errors for common authoring issues such as duplicate ids, generated ids, broken dependencies, unattached proofs or solutions, empty bodies, unsupported `mn...` environments, and invalid metadata.

```bash
math-notes-site build examples/topology/notes.tex --out site --strict
math-notes-site build examples/topology/notes.tex --out site --diagnostics-json diagnostics.json
math-notes-site build examples/topology/notes.tex --out site --allow-errors
```

`--strict` treats warnings as build-blocking. `--allow-errors` renders anyway after printing diagnostics.

## Development

Run tests with:

```bash
pytest
```

The LaTeX extractor is intentionally narrow. It only supports the `mnDefinition`, `mnTheorem`, `mnLemma`, `mnProposition`, `mnCorollary`, `mnProof`, `mnExample`, `mnExercise`, `mnSolution`, and `mnNotation` environments.

For document structure, `.tex` files may use `\mnCourse{...}`, `\mnChapter{...}`, and `\mnSection{...}` with `id`, `title`, and optional `number` metadata. Items are assigned to the current section until another section command appears.
