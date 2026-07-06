from pathlib import Path

from typer.testing import CliRunner

from math_notes_site.cli import app
from math_notes_site.extractor import extract_items, extract_site_data, extract_structured_site_data, parse_metadata
from math_notes_site.graph import build_dependency_graph


def test_parse_metadata_with_braces_and_comma_separated_tags() -> None:
    metadata = parse_metadata(
        """
        id=heine-borel,
        title={Heine--Borel Theorem},
        tags={compactness,Rn,closed,bounded},
        uses={bolzano-weierstrass,closed-subsets},
        number=4.1
        """
    )

    assert metadata["id"] == "heine-borel"
    assert metadata["title"] == "Heine--Borel Theorem"
    assert metadata["tags"] == ["compactness", "Rn", "closed", "bounded"]
    assert metadata["uses"] == ["bolzano-weierstrass", "closed-subsets"]
    assert metadata["number"] == "4.1"


def test_extracts_one_theorem() -> None:
    items = extract_items(
        r"""
        \begin{mnTheorem}[
        id=compact-closed,
        title={Compact implies closed},
        tags={compactness,closed-sets}
        ]
        Compact subsets of Hausdorff spaces are closed.
        \end{mnTheorem}
        """
    )

    assert len(items) == 1
    assert items[0].id == "compact-closed"
    assert items[0].type == "theorem"
    assert items[0].title == "Compact implies closed"


def test_attaches_proof_to_previous_theorem() -> None:
    items = extract_items(
        r"""
        \begin{mnLemma}[id=bounded-subsequence,title={Bounded subsequence}]
        Every bounded sequence has a useful subsequence.
        \end{mnLemma}

        \begin{mnProof}
        Choose nested intervals.
        \end{mnProof}
        """
    )

    assert len(items) == 1
    assert items[0].proof is not None
    assert "Choose nested intervals" in items[0].proof


def test_attaches_solution_to_previous_exercise() -> None:
    items = extract_items(
        r"""
        \begin{mnExercise}[id=closed-complement,title={Closed complement}]
        Prove the complement criterion.
        \end{mnExercise}

        \begin{mnSolution}
        Use open balls around points outside the set.
        \end{mnSolution}
        """
    )

    assert len(items) == 1
    assert items[0].solution is not None
    assert "open balls" in items[0].solution


def test_parses_course_command() -> None:
    site_data = extract_structured_site_data(
        r"""
        \mnCourse{id=topology,title={Topology}}
        \begin{mnDefinition}[id=x,title={X}]
        Body.
        \end{mnDefinition}
        """
    )

    assert site_data.courses[0].id == "topology"
    assert site_data.courses[0].title == "Topology"


def test_parses_chapter_command() -> None:
    site_data = extract_structured_site_data(
        r"""
        \mnCourse{id=topology,title={Topology}}
        \mnChapter{id=compactness,number=4,title={Compactness}}
        \begin{mnDefinition}[id=x,title={X}]
        Body.
        \end{mnDefinition}
        """
    )

    chapter = site_data.courses[0].chapters[0]
    assert chapter.id == "compactness"
    assert chapter.number == "4"
    assert chapter.title == "Compactness"


def test_parses_section_command() -> None:
    site_data = extract_structured_site_data(
        r"""
        \mnChapter{id=compactness,number=4,title={Compactness}}
        \mnSection{id=heine-borel-section,number=4.1,title={Heine--Borel Theorem}}
        \begin{mnTheorem}[id=heine-borel,title={Heine--Borel Theorem}]
        Body.
        \end{mnTheorem}
        """
    )

    section = site_data.courses[0].chapters[0].sections[0]
    assert section.id == "heine-borel-section"
    assert section.number == "4.1"
    assert section.title == "Heine--Borel Theorem"


def test_assigns_items_to_current_section() -> None:
    site_data = extract_structured_site_data(
        r"""
        \mnCourse{id=topology,title={Topology}}
        \mnChapter{id=compactness,number=4,title={Compactness}}
        \mnSection{id=compact-spaces,number=4.1,title={Compact Spaces}}
        \begin{mnDefinition}[id=compact-space,title={Compact space}]
        Body.
        \end{mnDefinition}
        \mnSection{id=heine-borel-section,number=4.2,title={Heine--Borel}}
        \begin{mnTheorem}[id=heine-borel,title={Heine--Borel}]
        Body.
        \end{mnTheorem}
        """
    )

    sections = site_data.courses[0].chapters[0].sections
    assert [item.id for item in sections[0].items] == ["compact-space"]
    assert [item.id for item in sections[1].items] == ["heine-borel"]


def test_fallback_structure_when_no_commands_are_provided() -> None:
    site_data = extract_structured_site_data(
        r"""
        \begin{mnDefinition}[id=compact-space,title={Compact space}]
        Body.
        \end{mnDefinition}
        """
    )

    course = site_data.courses[0]
    assert course.id == "default"
    assert course.title == "Notes"
    assert course.chapters[0].title == "Main"
    assert course.chapters[0].sections[0].title == "Main"
    assert course.chapters[0].sections[0].items[0].id == "compact-space"


def test_builds_site_data_from_tex_file() -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    assert site_data.courses[0].id == "topology"
    assert site_data.courses[0].title == "Topology"
    assert any(chapter.id == "compactness" for chapter in site_data.courses[0].chapters)
    assert any(item.id == "heine-borel" for item in site_data.all_items())
    assert any(item.type == "notation" for item in site_data.all_items())


def test_cli_build_from_tex_file(tmp_path: Path) -> None:
    runner = CliRunner()

    result = runner.invoke(
        app,
        ["build", "examples/topology/notes.tex", "--out", str(tmp_path)],
    )

    assert result.exit_code == 0, result.output
    assert (tmp_path / "index.html").exists()
    assert (tmp_path / "items" / "heine-borel.html").exists()
    assert (tmp_path / "search.json").exists()
    assert (tmp_path / "data.json").exists()
    assert (tmp_path / "graph.html").exists()


def test_graph_from_tex_includes_dependency_edges() -> None:
    site_data = extract_site_data(Path("examples/topology/notes.tex"))

    graph = build_dependency_graph(site_data)

    assert "bolzano-weierstrass --> heine-borel" in graph
    assert "closed-subsets --> heine-borel" in graph
