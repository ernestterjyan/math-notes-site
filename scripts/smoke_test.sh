#!/usr/bin/env bash
set -euo pipefail

python -m pytest
math-notes-site build examples/topology/notes.tex --out site
math-notes-site build examples/courses --out site-multicourse
