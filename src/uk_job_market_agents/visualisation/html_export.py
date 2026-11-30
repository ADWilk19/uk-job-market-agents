"""Export interactive figures as self-contained offline HTML."""

from pathlib import Path

import plotly.graph_objects as go

from uk_job_market_agents.visualisation.figures import (
    build_analytical_eligibility_figure,
    build_processing_outcomes_figure,
    build_role_salary_coverage_figure,
)
from uk_job_market_agents.visualisation.report_reader import (
    read_visualisation_reports,
)


def write_figure_html(
    figure: go.Figure,
    path: Path,
    *,
    div_id: str,
) -> None:
    """Write a self-contained interactive HTML document."""

    html = figure.to_html(
        full_html=True,
        include_plotlyjs=True,
        div_id=div_id,
        config={
            "responsive": True,
            "displaylogo": False,
        },
        default_width="100%",
    )

    path.write_text(
        html,
        encoding="utf-8",
        newline="\n",
    )


def export_visualisation_reports(
    report_dir: Path,
    output_dir: Path,
    *,
    dataset_label: str,
) -> tuple[Path, ...]:
    """Build and export figures from validated CSV reports."""

    batch, report = read_visualisation_reports(report_dir)

    figures = {
        "processing_outcomes": build_processing_outcomes_figure(
            batch,
            dataset_label=dataset_label,
        ),
        "analytical_eligibility": build_analytical_eligibility_figure(
            report.samples,
            dataset_label=dataset_label,
        ),
        "role_salary_coverage": build_role_salary_coverage_figure(
            report,
            dataset_label=dataset_label,
        ),
    }

    destinations = [output_dir / f"{name}.html" for name in figures]
    sources = [report_dir / name for name in (
        "jobs.csv", "batch_summary.csv", "analytical_samples.csv",
        "role_family_summary.csv",
    )]

    def aliases(left: Path, right: Path) -> bool:
        return left.resolve() == right.resolve() or (
            left.exists() and right.exists() and left.samefile(right)
        )

    # Preflight the whole set before overwriting any output, including aliases.
    for index, destination in enumerate(destinations):
        if destination.is_dir():
            raise ValueError("HTML output must be a file")
        if any(aliases(destination, other) for other in sources + destinations[:index]):
            raise ValueError("HTML outputs must not alias source reports or each other")

    output_dir.mkdir(parents=True, exist_ok=True)

    paths = []

    for name, figure in figures.items():
        path = output_dir / f"{name}.html"

        write_figure_html(
            figure,
            path,
            div_id=name,
        )

        paths.append(path)

    return tuple(paths)
