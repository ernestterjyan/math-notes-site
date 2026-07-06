# Examples

This directory contains small notes projects that exercise the current `math-notes-site` MVP.

## `topology/notes.tex`

A single compileable topology notes file using the semantic LaTeX package.

Build the website:

```bash
math-notes-site build examples/topology/notes.tex --out site
```

Compile the PDF, then build with automatic PDF linking:

```bash
cd examples/topology
pdflatex notes.tex
cd ../..
math-notes-site build examples/topology/notes.tex --out site
```

The build copies `examples/topology/notes.pdf` to `site/assets/pdfs/notes.pdf` when the PDF exists.

## `topology/mock_data.json`

A structured JSON version of the topology notes. This is useful for renderer tests and for seeing the target data model without reading the extractor.

```bash
math-notes-site build examples/topology/mock_data.json --out site
```

## `courses/`

A multi-course directory example:

```text
courses/
├─ topology/
│  └─ notes.tex
├─ complex-analysis/
│  └─ notes.tex
└─ dynamical-systems/
   └─ notes.tex
```

Build all courses into one site:

```bash
math-notes-site build examples/courses --out site-multicourse
```

Directory builds recursively discover `.tex` files, merge courses by `\mnCourse` id, and generate global search, tags, collections, and dependency graph pages.

This multi-course example also powers the GitHub Pages live demo. The deployment workflow builds `examples/courses` into `site/` during the GitHub Actions run.
