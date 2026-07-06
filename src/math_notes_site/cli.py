from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from .renderer import build_site

app = typer.Typer(help="Build a static website from mathematical notes data.", no_args_is_help=True)
console = Console()


@app.callback()
def main() -> None:
    """Static site generator for mathematical lecture notes."""


@app.command()
def build(
    input_path: Path = typer.Argument(..., exists=True, readable=True, dir_okay=False, help="Input SiteData JSON or semantic LaTeX file."),
    out: Path = typer.Option(Path("site"), "--out", "-o", help="Output directory for the generated site."),
) -> None:
    """Build a static notes website."""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        progress.add_task("Rendering static site", total=None)
        try:
            build_site(input_path, out)
        except ValueError as exc:
            raise typer.BadParameter(str(exc), param_hint="INPUT_PATH") from exc

    console.print(f"[green]Built site[/green] at [bold]{out}[/bold]")


if __name__ == "__main__":
    app()
