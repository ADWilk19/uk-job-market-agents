"""Interactive figures built from validated analytical reports."""

import plotly.graph_objects as go

from uk_job_market_agents.analytics.analytical_dataset import (
    AnalyticalSampleSummary,
)
from uk_job_market_agents.analytics.analytical_report import (
    AnalyticalReport,
)
from uk_job_market_agents.analytics.batch_summary import (
    BatchSummary,
)


COLOUR_VERIFIED = "#28866f"
COLOUR_NEUTRAL = "#75879a"
COLOUR_ROLE = "#487fae"
COLOUR_REVIEW = "#c39337"
COLOUR_FAILED = "#b95757"
COLOUR_AXIS = "#d1d5db"

DEFAULT_TEMPLATE = "plotly_white"


def _format_percentage(rate: float | None) -> str:
    return f"{rate:.1%}" if rate is not None else "N/A"


def _source_annotation(filename: str) -> dict:
    return dict(
        text=f"Source: {filename}",
        x=0,
        y=0,
        xref="paper",
        yref="paper",
        yshift=-50,
        showarrow=False,
        xanchor="left",
        yanchor="top",
        align="left",
    )


def build_processing_outcomes_figure(
    summary: BatchSummary,
    *,
    dataset_label: str,
) -> go.Figure:
    """Visualise processing outcomes against the source population."""

    labels = [
        "Processed",
        "Review required",
        "Failed",
    ]

    counts = [
        summary.processed,
        summary.review_required,
        summary.failed,
    ]

    rates = [
        summary.processed_rate,
        summary.review_rate,
        summary.failure_rate,
    ]

    percentages = [
        _format_percentage(rate if summary.total else None)
        for rate in rates
    ]

    figure = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=counts,
                customdata=[
                    [summary.total, percentage]
                    for percentage in percentages
                ],
                text=[
                    f"{count} ({percentage})"
                    for count, percentage in zip(
                        counts, percentages
                    )
                ],
                textposition="outside",
                cliponaxis=False,
                marker_color=[
                    COLOUR_VERIFIED,
                    COLOUR_REVIEW,
                    COLOUR_FAILED,
                ],
                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Advertisements: %{y}<br>"
                    "Source population: %{customdata[0]}<br>"
                    "Share: %{customdata[1]}"
                    "<extra></extra>"
                ),
            )
        ]
    )

    figure.update_layout(
        title={
            "text": (
                "Advertisement processing outcomes"
                f"<br><sup>{dataset_label} | "
                f"Source population: {summary.total}</sup>"
            ),
        },
        template=DEFAULT_TEMPLATE,
        xaxis_title="Processing status",
        showlegend=False,
        height=420,
        margin=dict(t=100, b=120, l=40, r=40),
        annotations=[
            _source_annotation("batch_summary.csv"),
        ],
    )

    figure.update_yaxes(
        rangemode="tozero",
        showticklabels=False,
        showgrid=False,
        zeroline=True,
        zerolinecolor=COLOUR_AXIS,
    )

    return figure


def build_analytical_eligibility_figure(
    summary: AnalyticalSampleSummary,
    *,
    dataset_label: str,
) -> go.Figure:
    """Visualise independent analytical eligibility populations."""

    labels = [
        "Source advertisements",
        "Approved role classifications",
        "Verified annual salaries",
    ]

    counts = [
        summary.total,
        summary.role_eligible.populated,
        summary.salary_eligible.populated,
    ]

    rates = [
        1.0 if summary.total else None,
        summary.role_eligible.rate,
        summary.salary_eligible.rate,
    ]

    percentages = [
        _format_percentage(rate)
        for rate in rates
    ]

    figure = go.Figure(
        data=[
            go.Bar(
                x=counts,
                y=labels,
                orientation="h",
                customdata=[
                    [summary.total, percentage]
                    for percentage in percentages
                ],
                text=[
                    f"{count} ({percentage})"
                    for count, percentage in zip(
                        counts, percentages
                    )
                ],
                textposition="outside",
                cliponaxis=False,
                marker_color=[
                    COLOUR_NEUTRAL,
                    COLOUR_ROLE,
                    COLOUR_VERIFIED,
                ],
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    "Advertisements: %{x}<br>"
                    "Source population: %{customdata[0]}<br>"
                    "Share: %{customdata[1]}"
                    "<extra></extra>"
                ),
            )
        ]
    )

    figure.update_layout(
        title={
            "text": (
                "Analytical eligibility"
                f"<br><sup>{dataset_label} | "
                f"Source population: {summary.total}</sup>"
            ),
        },
        template=DEFAULT_TEMPLATE,
        showlegend=False,
        height=420,
        margin=dict(t=100, b=120, l=40, r=110),
        annotations=[
            {
                **_source_annotation("analytical_samples.csv"),
                "text": (
                    "Source: analytical_samples.csv"
                    "<br>Role and salary eligibility are "
                    "independent populations."
                ),
            },
        ],
    )

    figure.update_xaxes(
        rangemode="tozero",
        showticklabels=False,
        showgrid=False,
        zeroline=True,
        zerolinecolor=COLOUR_AXIS,
    )

    figure.update_yaxes(
        autorange="reversed",
        automargin=True,
    )

    return figure


def build_role_salary_coverage_figure(
    report: AnalyticalReport,
    *,
    dataset_label: str,
) -> go.Figure:
    """Visualise verified salary coverage within approved role families."""

    groups = report.groups

    labels = [
        group.role_family.value.replace("_", " ").title()
        for group in groups
    ]

    totals = [
        group.role_count
        for group in groups
    ]

    verified = [
        group.verified_salary_count
        for group in groups
    ]

    unverified = [
        total - count
        for total, count in zip(totals, verified)
    ]

    coverage = [
        _format_percentage(count / total if total else None)
        for count, total in zip(verified, totals)
    ]

    customdata = [
        [total, percentage]
        for total, percentage in zip(totals, coverage)
    ]

    figure = go.Figure()

    for name, counts, colour in [
        ("Verified annual salary", verified, COLOUR_VERIFIED),
        ("No verified annual salary", unverified, COLOUR_NEUTRAL),
    ]:
        figure.add_trace(
            go.Bar(
                name=name,
                x=counts,
                y=labels,
                orientation="h",
                marker_color=colour,
                customdata=customdata,
                text=[
                    str(count) if count else ""
                    for count in counts
                ],
                textposition="inside",
                textfont=dict(color="white"),
                hovertemplate=(
                    "<b>%{y}</b><br>"
                    f"{name}: %{{x}}<br>"
                    "Role population: %{customdata[0]}<br>"
                    "Verified salary coverage: "
                    "%{customdata[1]}"
                    "<extra></extra>"
                ),
                insidetextanchor="middle",
            )
        )

    figure.update_layout(
        title={
            "text": (
                "Verified annual salary coverage by role family"
                f"<br><sup>{dataset_label} | "
                "Approved role population: "
                f"{report.samples.role_eligible.populated}"
                "</sup>"
            )
        },
        template=DEFAULT_TEMPLATE,
        barmode="stack",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            traceorder="normal",
        ),
        height=max(360, 240 + 65 * len(groups)),
        margin=dict(t=130, b=120, l=40, r=40),
        annotations=[
            _source_annotation("role_family_summary.csv"),
        ],
    )

    figure.update_xaxes(
        title_text="Advertisements",
        rangemode="tozero",
        dtick=1 if max(totals, default=0) <= 10 else None,
        showgrid=False,
    )

    figure.update_yaxes(
        autorange="reversed",
        automargin=True,
    )

    if not groups:
        figure.add_annotation(
            text="No approved role classifications available.",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )

        figure.update_xaxes(visible=False)
        figure.update_yaxes(visible=False)
        figure.update_layout(showlegend=False)

    return figure
