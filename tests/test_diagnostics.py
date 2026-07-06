import json
from pathlib import Path

from typer.testing import CliRunner

from math_notes_site.cli import app
from math_notes_site.extractor import extract_structured_site


def diagnostic_codes(source: str) -> list[str]:
    return [diagnostic.code for diagnostic in extract_structured_site(source).diagnostics]


def test_duplicate_ids_produce_error() -> None:
    result = extract_structured_site(
        r"""
        \begin{mnDefinition}[id=duplicate,title={First}]
        Body.
        \end{mnDefinition}
        \begin{mnTheorem}[id=duplicate,title={Second}]
        Body.
        \end{mnTheorem}
        """
    )

    diagnostics = result.diagnostics
    assert any(diagnostic.code == "MNS001" and diagnostic.level == "error" for diagnostic in diagnostics)


def test_broken_uses_dependency_produces_warning() -> None:
    result = extract_structured_site(
        r"""
        \begin{mnTheorem}[id=heine-borel,title={Heine--Borel},uses={missing-result}]
        Body.
        \end{mnTheorem}
        """
    )

    assert any(diagnostic.code == "MNS004" and diagnostic.level == "warning" for diagnostic in result.diagnostics)


def test_proof_without_theorem_produces_warning() -> None:
    assert "MNS005" in diagnostic_codes(
        r"""
        \begin{mnProof}
        No theorem yet.
        \end{mnProof}
        """
    )


def test_solution_without_exercise_produces_warning() -> None:
    assert "MNS006" in diagnostic_codes(
        r"""
        \begin{mnSolution}
        No exercise yet.
        \end{mnSolution}
        """
    )


def test_missing_title_produces_warning() -> None:
    assert "MNS007" in diagnostic_codes(
        r"""
        \begin{mnTheorem}[id=untitled]
        Body.
        \end{mnTheorem}
        """
    )


def test_empty_body_produces_warning() -> None:
    assert "MNS008" in diagnostic_codes(
        r"""
        \begin{mnDefinition}[id=empty,title={Empty}]
        \end{mnDefinition}
        """
    )


def test_unsupported_mn_environment_produces_warning() -> None:
    assert "MNS009" in diagnostic_codes(
        r"""
        \begin{mnRemark}
        Unsupported.
        \end{mnRemark}
        """
    )


def test_invalid_metadata_syntax_produces_error() -> None:
    result = extract_structured_site(
        r"""
        \begin{mnDefinition}[id broken,title={Bad}]
        Body.
        \end{mnDefinition}
        """
    )

    assert any(diagnostic.code == "MNS010" and diagnostic.level == "error" for diagnostic in result.diagnostics)


def test_strict_mode_fails_on_warnings(tmp_path: Path) -> None:
    tex_path = tmp_path / "warning.tex"
    tex_path.write_text(
        r"""
        \begin{mnTheorem}[id=uses-missing,title={Uses missing},uses={missing}]
        Body.
        \end{mnTheorem}
        """,
        encoding="utf-8",
    )
    runner = CliRunner()

    result = runner.invoke(app, ["build", str(tex_path), "--out", str(tmp_path / "site"), "--strict"])

    assert result.exit_code == 1
    assert "Warning MNS004" in result.output
    assert not (tmp_path / "site" / "index.html").exists()


def test_allow_errors_allows_build_despite_errors(tmp_path: Path) -> None:
    tex_path = tmp_path / "duplicate.tex"
    tex_path.write_text(
        r"""
        \begin{mnDefinition}[id=duplicate,title={First}]
        Body.
        \end{mnDefinition}
        \begin{mnTheorem}[id=duplicate,title={Second}]
        Body.
        \end{mnTheorem}
        """,
        encoding="utf-8",
    )
    out = tmp_path / "site"
    runner = CliRunner()

    result = runner.invoke(app, ["build", str(tex_path), "--out", str(out), "--allow-errors"])

    assert result.exit_code == 0, result.output
    assert "Error MNS001" in result.output
    assert (out / "index.html").exists()


def test_diagnostics_json_writes_valid_json(tmp_path: Path) -> None:
    tex_path = tmp_path / "warning.tex"
    diagnostics_path = tmp_path / "diagnostics.json"
    tex_path.write_text(
        r"""
        \begin{mnTheorem}[id=uses-missing,title={Uses missing},uses={missing}]
        Body.
        \end{mnTheorem}
        """,
        encoding="utf-8",
    )
    runner = CliRunner()

    result = runner.invoke(
        app,
        ["build", str(tex_path), "--out", str(tmp_path / "site"), "--diagnostics-json", str(diagnostics_path)],
    )

    assert result.exit_code == 0, result.output
    data = json.loads(diagnostics_path.read_text(encoding="utf-8"))
    assert data[0]["code"] == "MNS004"
    assert data[0]["level"] == "warning"


def test_normal_notes_tex_has_no_diagnostics() -> None:
    result = extract_structured_site(Path("examples/topology/notes.tex").read_text(encoding="utf-8"))

    assert result.diagnostics == []
