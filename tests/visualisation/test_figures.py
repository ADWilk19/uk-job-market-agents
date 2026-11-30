"""Tests for interactive analytical figures."""

import pytest

from uk_job_market_agents.analytics.analytical_dataset import (
    AnalyticalSampleSummary,
)
from uk_job_market_agents.analytics.analytical_report import (
    AnalyticalReport,
)
from uk_job_market_agents.analytics.batch_summary import (
    BatchSummary,
)
from uk_job_market_agents.analytics.data_quality import (
    CoverageMetric,
)
from uk_job_market_agents.analytics.grouped_summary import (
    RoleFamilySummary,
)
from uk_job_market_agents.visualisation.figures import (
    build_processing_outcomes_figure,
    build_analytical_eligibility_figure,
    build_role_salary_coverage_figure,
)


@pytest.fixture
def batch_summary():
    return BatchSummary(
        total=6,
        processed=4,
        review_required=1,
        failed=1,
    )


@pytest.fixture
def processing_figure(batch_summary):
    return build_processing_outcomes_figure(
        batch_summary,
        dataset_label="Synthetic demonstration",
    )


def test_processing_figure_preserves_counts(
    processing_figure,
):
    assert len(processing_figure.data) == 1

    trace = processing_figure.data[0]

    assert trace.type == "bar"

    assert list(trace.x) == [
        "Processed",
        "Review required",
        "Failed",
    ]

    assert list(trace.y) == [4, 1, 1]


def test_processing_figure_displays_percentages(
    processing_figure,
):
    assert list(processing_figure.data[0].text) == [
        "4 (66.7%)",
        "1 (16.7%)",
        "1 (16.7%)",
    ]


def test_processing_figure_preserves_denominator(
    processing_figure,
):
    assert [
        list(row)
        for row in processing_figure.data[0].customdata
    ] == [
        [6, "66.7%"],
        [6, "16.7%"],
        [6, "16.7%"],
    ]


def test_processing_figure_displays_provenance(
    processing_figure,
):
    title = processing_figure.layout.title.text

    assert "Synthetic demonstration" in title
    assert "Source population: 6" in title

    assert any(
        "batch_summary.csv" in annotation.text
        for annotation in processing_figure.layout.annotations
    )


def test_processing_figure_handles_empty_population():
    summary = BatchSummary(
        total=0,
        processed=0,
        review_required=0,
        failed=0,
    )

    figure = build_processing_outcomes_figure(
        summary,
        dataset_label="Empty demonstration",
    )

    trace = figure.data[0]

    assert list(trace.y) == [0, 0, 0]
    assert list(trace.text) == ["0 (N/A)"] * 3

    assert [
        list(row) for row in trace.customdata
    ] == [[0, "N/A"]] * 3


def test_processing_figure_does_not_mutate_summary(
    batch_summary,
):
    original = batch_summary.model_dump()

    build_processing_outcomes_figure(
        batch_summary,
        dataset_label="Synthetic demonstration",
    )

    assert batch_summary.model_dump() == original


@pytest.mark.parametrize(
    "total, role_count, salary_count, expected_text",
    [
        (
            6, 4, 1,
            ["6 (100.0%)", "4 (66.7%)", "1 (16.7%)"],
        ),
        (
            6, 1, 4,
            ["6 (100.0%)", "1 (16.7%)", "4 (66.7%)"],
        ),
        (
            6, 0, 0,
            ["6 (100.0%)", "0 (0.0%)", "0 (0.0%)"],
        ),
        (
            0, 0, 0,
            ["0 (N/A)", "0 (N/A)", "0 (N/A)"],
        ),
    ],
    ids=[
        "synthetic-demonstration",
        "salary-exceeds-role",
        "no-eligible-records",
        "empty-population",
    ],
)
def test_analytical_eligibility_figure(
    total,
    role_count,
    salary_count,
    expected_text,
):
    summary = AnalyticalSampleSummary(
        total=total,
        role_eligible=CoverageMetric(
            populated=role_count,
            total=total,
            rate=role_count / total if total else None,
        ),
        salary_eligible=CoverageMetric(
            populated=salary_count,
            total=total,
            rate=salary_count / total if total else None,
        ),
    )

    original = summary.model_dump()

    figure = build_analytical_eligibility_figure(
        summary,
        dataset_label="Controlled test",
    )

    assert len(figure.data) == 1

    trace = figure.data[0]

    assert trace.type == "bar"
    assert trace.orientation == "h"

    assert list(trace.y) == [
        "Source advertisements",
        "Approved role classifications",
        "Verified annual salaries",
    ]

    assert list(trace.x) == [
        total,
        role_count,
        salary_count,
    ]

    assert list(trace.text) == expected_text

    assert [
        list(row) for row in trace.customdata
    ] == [
        [total, label.split("(", 1)[1].rstrip(")")]
        for label in expected_text
    ]

    assert "Controlled test" in figure.layout.title.text

    assert (
        f"Source population: {total}"
        in figure.layout.title.text
    )

    assert any(
        "analytical_samples.csv" in annotation.text
        for annotation in figure.layout.annotations
    )

    assert summary.model_dump() == original


def test_role_salary_coverage_figure():
    report = AnalyticalReport(
        samples=AnalyticalSampleSummary(
            total=10,
            role_eligible=CoverageMetric(
                populated=8,
                total=10,
                rate=0.8,
            ),
            salary_eligible=CoverageMetric(
                populated=4,
                total=10,
                rate=0.4,
            ),
        ),
        groups=[
            RoleFamilySummary(
                role_family="analytics_engineering",
                role_count=2,
                verified_salary_count=2,
            ),
            RoleFamilySummary(
                role_family="data_engineering",
                role_count=4,
                verified_salary_count=1,
            ),
            RoleFamilySummary(
                role_family="data_science",
                role_count=2,
                verified_salary_count=0,
            ),
        ],
    )

    original = report.model_dump()

    figure = build_role_salary_coverage_figure(
        report,
        dataset_label="Controlled test",
    )

    assert len(figure.data) == 2

    verified, unverified = figure.data

    assert verified.name == "Verified annual salary"
    assert unverified.name == "No verified annual salary"

    assert list(verified.y) == list(unverified.y) == [
        "Analytics Engineering",
        "Data Engineering",
        "Data Science",
    ]

    assert list(verified.x) == [2, 1, 0]
    assert list(unverified.x) == [0, 3, 2]

    expected_customdata = [
        [2, "100.0%"],
        [4, "25.0%"],
        [2, "0.0%"],
    ]

    for trace in figure.data:
        assert trace.orientation == "h"
        assert [
            list(row) for row in trace.customdata
        ] == expected_customdata

    assert figure.layout.barmode == "stack"

    assert sum(verified.x) == 3
    assert sum(unverified.x) == 5

    assert "Controlled test" in figure.layout.title.text
    assert (
        "Approved role population: 8"
        in figure.layout.title.text
    )

    assert any(
        "role_family_summary.csv" in annotation.text
        for annotation in figure.layout.annotations
    )

    assert report.model_dump() == original


@pytest.mark.parametrize("total", [0, 6])
def test_role_salary_coverage_without_approved_roles(total):
    report = AnalyticalReport(
        samples=AnalyticalSampleSummary(
            total=total,
            role_eligible=CoverageMetric(
                populated=0,
                total=total,
                rate=0.0 if total else None,
            ),
            salary_eligible=CoverageMetric(
                populated=0,
                total=total,
                rate=0.0 if total else None,
            ),
        ),
        groups=[],
    )

    figure = build_role_salary_coverage_figure(
        report,
        dataset_label="Controlled test",
    )

    assert all(
        len(trace.x) == 0
        for trace in figure.data
    )

    assert any(
        "No approved role classifications available."
        in annotation.text
        for annotation in figure.layout.annotations
    )

    assert figure.layout.xaxis.visible is False
    assert figure.layout.yaxis.visible is False
    assert figure.layout.showlegend is False
