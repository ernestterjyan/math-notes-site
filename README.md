# math-notes-site

`math-notes-site` is a static site generator for mathematical lecture notes written with small semantic LaTeX environments.

It lets the same source notes compile as a normal PDF and build into a clean website with theorem pages, definitions, exercises, tags, search, and dependency graphs. The project is intentionally narrow today: it does not try to parse arbitrary LaTeX. It extracts only the custom `mn...` commands and environments defined by this repository.

## Why This Exists

Mathematical lecture notes usually contain more structure than a PDF can expose: theorems depend on earlier definitions, exercises belong to sections, notation should be easy to find, and search should understand titles and tags. `math-notes-site` keeps authors in LaTeX while making that structure available on the web.

## Current MVP Features

- Build from semantic `.tex` files, structured JSON files, or directories of courses.
- Course -> Chapter -> Section -> NoteItem data model.
- Theorem, definition, example, exercise, notation, proof, and solution extraction.
- Multi-course static sites with global search, tags, collection pages, and dependency graph.
- Rich diagnostics for duplicate ids, missing titles, broken dependencies, unsupported environments, and metadata errors.
- PDF integration when a compiled PDF exists next to the `.tex` file.
- Plain static output: HTML, CSS, JavaScript, MathJax, and Mermaid. No server or frontend framework.
- A small LaTeX package, `latex/mathnotessite.sty`, so semantic notes still compile with LaTeX.

## Live Demo

Live demo: https://ernestterjyan.github.io/math-notes-site/

The live demo is generated from `examples/courses` by the `GitHub Pages Demo` workflow. On every push to `main`, the workflow installs the package, runs:

```bash
math-notes-site build examples/courses --out site
```

and deploys the generated `site/` directory to GitHub Pages.

To enable this in a repository:

1. Open the repository on GitHub.
2. Go to **Settings > Pages**.
3. Set **Build and deployment > Source** to **GitHub Actions**.
4. Push to `main` and wait for the `GitHub Pages Demo` workflow to finish.

If the Pages workflow fails with “Get Pages site failed”, enable Pages manually in GitHub: **Settings → Pages → Build and deployment → Source → GitHub Actions**.

## Installation

Install in editable mode with development dependencies:

```bash
pip install -e ".[dev]"
```

This installs the CLI command:

```bash
math-notes-site --help
```

## Quickstart: One TeX File

Build the topology example:

```bash
math-notes-site build examples/topology/notes.tex --out site
```

Serve the generated files locally:

```bash
python -m http.server --directory site 8000
```

Then visit:

```text
http://localhost:8000
```

## Quickstart: Multiple Courses

A directory build recursively discovers `.tex` files and merges them into one site:

```bash
math-notes-site build examples/courses --out site
```

Example layout:

```text
examples/courses/
├─ topology/
│  └─ notes.tex
├─ complex-analysis/
│  └─ notes.tex
└─ dynamical-systems/
   └─ notes.tex
```

Each file should preferably define a course:

```tex
\mnCourse{id=topology,title={Topology}}
```

If a file has no `\mnCourse`, the course id and title are inferred from the parent folder name. Item ids are still globally unique across the whole site.

## PDF Workflow

The website can link to a compiled PDF.

```bash
cd examples/topology
pdflatex notes.tex
cd ../..
math-notes-site build examples/topology/notes.tex --out site
```

If `notes.pdf` exists next to `notes.tex`, it is copied to:

```text
site/assets/pdfs/notes.pdf
```

For directory builds, PDFs are detected per course and copied under:

```text
site/assets/pdfs/<course-id>/
```

You can also pass a PDF explicitly or disable PDF handling:

```bash
math-notes-site build examples/topology/notes.tex --out site --pdf examples/topology/notes.pdf
math-notes-site build examples/topology/notes.tex --out site --no-pdf
```

## LaTeX Package Usage

Use the package from a notes file:

```tex
\documentclass{article}
\usepackage{../../latex/mathnotessite}

\begin{document}
\mnCourse{id=topology,title={Topology}}
\mnChapter{id=compactness,number=4,title={Compactness}}
\mnSection{id=heine-borel-section,number=4.1,title={Heine--Borel Theorem}}

\begin{mnTheorem}[
id=heine-borel,
title={Heine--Borel Theorem},
tags={compactness,Rn,closed,bounded},
uses={bolzano-weierstrass,closed-subsets}
]
A subset $K \subset \mathbb{R}^n$ is compact if and only if it is closed and bounded.
\end{mnTheorem}

\begin{mnProof}
Proof text can remain ordinary LaTeX.
\end{mnProof}
\end{document}
```

The package accepts metadata keys used by the extractor and renders readable theorem-like blocks in the PDF.

## Semantic Environments

Supported note environments:

```tex
\begin{mnDefinition}[id=compact-space,title={Compact space},tags={topology,compactness}]
A topological space $X$ is compact if every open cover has a finite subcover.
\end{mnDefinition}

\begin{mnExercise}[id=compact-exercise,title={Finite subcovers},uses={compact-space}]
Show that every finite space is compact.
\end{mnExercise}

\begin{mnSolution}
Use the whole finite cover and discard duplicates.
\end{mnSolution}
```

Currently supported environments are `mnDefinition`, `mnTheorem`, `mnLemma`, `mnProposition`, `mnCorollary`, `mnProof`, `mnExample`, `mnExercise`, `mnSolution`, and `mnNotation`.

Supported structure commands are `\mnCourse{...}`, `\mnChapter{...}`, and `\mnSection{...}`.

## Generated Output

A build writes plain static files such as:

```text
site/
├─ index.html
├─ items/<item-id>.html
├─ theorems/index.html
├─ definitions/index.html
├─ exercises/index.html
├─ examples/index.html
├─ notation/index.html
├─ tags/index.html
├─ tags/<tag>.html
├─ graph.html
├─ search.json
├─ data.json
└─ assets/
   ├─ style.css
   ├─ search.js
   └─ pdfs/
```

## Diagnostics

The build command prints warnings and errors for common authoring mistakes:

```bash
math-notes-site build examples/topology/notes.tex --out site --strict
math-notes-site build examples/topology/notes.tex --out site --diagnostics-json diagnostics.json
math-notes-site build examples/topology/notes.tex --out site --allow-errors
```

Examples of checks:

- duplicate item ids
- broken `uses={...}` dependencies
- missing titles or empty bodies
- proof blocks without a previous theorem-like item
- solution blocks without a previous exercise
- unsupported custom `mn...` environments
- invalid metadata syntax

`--strict` treats warnings as build-blocking. `--allow-errors` renders anyway after printing diagnostics.

## Development Setup

```bash
pip install -e ".[dev]"
python -m pytest
```

Run the smoke test script:

```bash
scripts/smoke_test.sh
```

Or run the same checks manually:

```bash
python -m pytest
math-notes-site build examples/topology/notes.tex --out site
math-notes-site build examples/courses --out site-multicourse
```

## Roadmap

- Better semantic LaTeX coverage while keeping extraction predictable.
- Richer theorem dependency views and notation indexes.
- Optional PDF page anchors or source links.
- More diagnostics and authoring guidance.
- Packaging hardening for distribution beyond editable installs.
- Eventually, carefully scoped import tools for existing LaTeX notes.

Arbitrary LaTeX parsing is intentionally out of scope for the current parser.
