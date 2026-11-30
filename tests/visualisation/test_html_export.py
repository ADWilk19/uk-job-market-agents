"""Integration tests for offline visualisation export."""

from html.parser import HTMLParser

import pytest

from examples.run_offline_demo import run_demo

from uk_job_market_agents.visualisation.html_export import (
    export_visualisation_reports,
)


EXPECTED_FILES = (
    "processing_outcomes.html",
    "analytical_eligibility.html",
    "role_salary_coverage.html",
)


class ScriptInspector(HTMLParser):
    """Identify externally referenced scripts."""

    def __init__(self):
        super().__init__()
        self.external_scripts = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            attributes = dict(attrs)

            if "src" in attributes:
                self.external_scripts.append(
                    attributes["src"]
                )


@pytest.fixture
def report_dir(tmp_path):
    directory = tmp_path / "reports"
    directory.mkdir()

    run_demo(directory)

    return directory


def test_exports_expected_html_files(report_dir, tmp_path):
    output_dir = tmp_path / "visualisations"

    paths = export_visualisation_reports(
        report_dir,
        output_dir,
        dataset_label="Synthetic demonstration",
    )

    assert tuple(path.name for path in paths) == EXPECTED_FILES

    assert {
        path.name for path in output_dir.iterdir()
    } == set(EXPECTED_FILES)

    for path in paths:
        html = path.read_text(encoding="utf-8")

        assert "<html>" in html
        assert "Plotly.newPlot(" in html
        assert f'id="{path.stem}"' in html
        assert "Synthetic demonstration" in html


def test_html_exports_embed_javascript(report_dir, tmp_path):
    paths = export_visualisation_reports(
        report_dir,
        tmp_path / "visualisations",
        dataset_label="Synthetic demonstration",
    )

    for path in paths:
        html = path.read_text(encoding="utf-8")

        inspector = ScriptInspector()
        inspector.feed(html)

        assert inspector.external_scripts == []
        assert "plotly.js" in html.lower()


def test_html_exports_are_reproducible(report_dir, tmp_path):
    output_dir = tmp_path / "visualisations"

    first_paths = export_visualisation_reports(
        report_dir,
        output_dir,
        dataset_label="Synthetic demonstration",
    )

    first_outputs = {
        path.name: path.read_bytes()
        for path in first_paths
    }

    second_paths = export_visualisation_reports(
        report_dir,
        output_dir,
        dataset_label="Synthetic demonstration",
    )

    second_outputs = {
        path.name: path.read_bytes()
        for path in second_paths
    }

    assert first_outputs == second_outputs


def test_export_does_not_modify_source_reports(
    report_dir,
    tmp_path,
):
    original = {
        path.name: path.read_bytes()
        for path in report_dir.glob("*.csv")
    }

    assert len(original) == 4

    export_visualisation_reports(
        report_dir,
        tmp_path / "visualisations",
        dataset_label="Synthetic demonstration",
    )

    current = {
        path.name: path.read_bytes()
        for path in report_dir.glob("*.csv")
    }

    assert current == original


def test_invalid_reports_prevent_html_export(
    report_dir,
    tmp_path,
):
    (report_dir / "batch_summary.csv").write_text(
        "invalid_header\n",
        encoding="utf-8",
    )

    output_dir = tmp_path / "visualisations"

    with pytest.raises(ValueError):
        export_visualisation_reports(
            report_dir,
            output_dir,
            dataset_label="Synthetic demonstration",
        )

    assert not output_dir.exists()


@pytest.mark.parametrize("alias_kind", ["symlink", "hardlink", "output"])
def test_output_aliases_are_rejected_before_any_write(report_dir, tmp_path, alias_kind):
    import os
    output = tmp_path / "visualisations"
    output.mkdir()
    first = output / EXPECTED_FILES[0]
    first.write_text("existing HTML", encoding="utf-8")
    target = first if alias_kind == "output" else report_dir / "jobs.csv"
    alias = output / EXPECTED_FILES[1]
    if alias_kind == "hardlink":
        os.link(target, alias)
    else:
        alias.symlink_to(target)
    original = {p: p.read_bytes() for p in [first, target]}
    with pytest.raises(ValueError, match="must not alias"):
        export_visualisation_reports(report_dir, output, dataset_label="Synthetic")
    assert all(p.read_bytes() == content for p, content in original.items())
    assert not (output / EXPECTED_FILES[2]).exists()
