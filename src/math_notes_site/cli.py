from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .diagnostics import Diagnostic, diagnostics_to_jsonable, has_blocking_diagnostics
from .pdf import detect_pdf_assets
from .renderer import SiteRenderer, load_input_result

app = typer.Typer(help="Build a static website from mathematical notes data.", no_args_is_help=True)
console = Console()


@app.callback()
def main() -> None:
    """Static site generator for mathematical lecture notes."""


@app.command()
def build(
    input_path: Path = typer.Argument(..., exists=True, readable=True, dir_okay=True, help="Input SiteData JSON file, semantic LaTeX file, or directory."),
    out: Path = typer.Option(Path("site"), "--out", "-o", help="Output directory for the generated site."),
    strict: bool = typer.Option(False, "--strict", help="Treat warnings as build-blocking diagnostics."),
    allow_errors: bool = typer.Option(False, "--allow-errors", help="Build even when error diagnostics are present."),
    diagnostics_json: Path | None = typer.Option(None, "--diagnostics-json", help="Write diagnostics to a JSON file."),
    pdf: Path | None = typer.Option(None, "--pdf", help="PDF file to copy and link from the generated site."),
    no_pdf: bool = typer.Option(False, "--no-pdf", help="Disable PDF auto-detection and copying."),
) -> None:
    """Build a static notes website."""
    try:
        result = load_input_result(input_path)
        pdf_assets = detect_pdf_assets(input_path, result.site_data, manual_pdf=pdf, no_pdf=no_pdf)
    except ValueError as exc:
        raise typer.BadParameter(str(exc), param_hint="INPUT_PATH") from exc

    _print_diagnostics(result.diagnostics)
    if diagnostics_json is not None:
        diagnostics_json.write_text(
            json.dumps(diagnostics_to_jsonable(result.diagnostics), indent=2),
            encoding="utf-8",
        )

    if has_blocking_diagnostics(result.diagnostics, strict=strict) and not allow_errors:
        console.print("[red]Build stopped because diagnostics require attention.[/red]")
        raise typer.Exit(code=1)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        progress.add_task("Rendering static site", total=None)
        source_path = input_path if input_path.is_file() and input_path.suffix.lower() == ".json" else None
        SiteRenderer().render(result.site_data, out, source_path=source_path, pdf_assets=pdf_assets)

    console.print(f"[green]Built site[/green] at [bold]{out}[/bold]")


def _print_diagnostics(diagnostics: list[Diagnostic]) -> None:
    for diagnostic in diagnostics:
        label = "Warning" if diagnostic.level == "warning" else "Error"
        style = "yellow" if diagnostic.level == "warning" else "red"
        location = _diagnostic_location(diagnostic)
        console.print(f"[{style}]{label} {diagnostic.code}:[/{style}] {diagnostic.message}{location}")


def _diagnostic_location(diagnostic: Diagnostic) -> str:
    if diagnostic.source_file and diagnostic.line:
        return f" ({diagnostic.source_file}:{diagnostic.line})"
    if diagnostic.source_file:
        return f" ({diagnostic.source_file})"
    return ""


if __name__ == "__main__":
    app()
