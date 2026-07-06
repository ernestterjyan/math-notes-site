# Architecture

`math-notes-site` is intentionally small. It turns structured mathematical notes into a static website without running a server or frontend framework.

## LaTeX Package Layer

`latex/mathnotessite.sty` defines the author-facing semantic commands and environments:

- document structure: `\mnCourse`, `\mnChapter`, `\mnSection`
- items: `mnDefinition`, `mnTheorem`, `mnLemma`, `mnProposition`, `mnCorollary`, `mnExample`, `mnExercise`, `mnNotation`
- attached blocks: `mnProof`, `mnSolution`

The package accepts metadata such as `id`, `title`, `tags`, `uses`, and `number` so the same `.tex` file can compile as a PDF and build as a website.

## Extractor

`src/math_notes_site/extractor.py` scans for the supported semantic commands and environments. It does not parse arbitrary LaTeX. The extractor returns an `ExtractionResult` containing `SiteData` plus diagnostics.

Directory builds recursively discover `.tex` files, extract each one, infer missing course identity from folder names when needed, and merge courses by id.

## Data Model

`src/math_notes_site/models.py` defines the main hierarchy:

```text
SiteData
└─ Course
   └─ Chapter
      └─ Section
         └─ NoteItem
```

`NoteItem` stores semantic fields such as `type`, `title`, `tags`, `uses`, `body`, `proof`, `solution`, and `source_file`.

## Diagnostics

`src/math_notes_site/diagnostics.py` validates extracted or JSON-loaded data. Diagnostics are independent of rendering so the CLI can decide whether to continue, fail in strict mode, or write a diagnostics JSON file.

## Renderer

`src/math_notes_site/renderer.py` renders Jinja templates from `templates/` into static HTML. It writes item pages, collection pages, tag pages, search data, graph page, copied CSS/JS assets, and optional PDF assets.

## Search and Graph

`src/math_notes_site/search.py` writes a simple `search.json` payload used by `assets/search.js` for client-side substring search.

`src/math_notes_site/graph.py` turns `uses` relationships into Mermaid syntax. Edges point from the used item to the current item.

## CLI

`src/math_notes_site/cli.py` wires loading, diagnostics, PDF detection, and rendering into:

```bash
math-notes-site build INPUT --out site
```

`INPUT` may be a JSON file, a `.tex` file, or a directory of `.tex` files.
