# Contributing

Thanks for your interest in `math-notes-site`. The project is still early, so the best contributions are small, well-tested improvements that keep the extractor predictable.

## Local Setup

```bash
pip install -e ".[dev]"
```

Run the test suite:

```bash
python -m pytest
```

Build the example sites:

```bash
math-notes-site build examples/topology/notes.tex --out site
math-notes-site build examples/courses --out site-multicourse
```

You can also run:

```bash
scripts/smoke_test.sh
```

## Code Style

- Keep the implementation simple and typed.
- Prefer small modules with clear responsibilities.
- Add tests for behavior changes, especially parser, diagnostics, rendering, and CLI behavior.
- Avoid unrelated formatting churn in files you are not changing.
- Keep generated site output plain static HTML/CSS/JS.

## Parser Feature Policy

The extractor intentionally does not parse arbitrary LaTeX. It recognizes only the custom semantic commands and environments used by this project.

When proposing parser features:

- Start with a concrete authoring syntax example.
- Explain what `SiteData` it should produce.
- Include diagnostics for likely mistakes.
- Add focused tests with realistic `.tex` snippets.
- Avoid introducing a full LaTeX parsing dependency unless there is a clear project decision to do so.

## Documentation and Examples

If you add user-facing behavior, update the README and examples where appropriate. Example notes should stay small enough to read but realistic enough to exercise the feature.

## Pull Request Checklist

- Tests pass with `python -m pytest`.
- Example builds work for both single-course and multi-course inputs.
- New behavior is documented.
- No generated site output is committed.
