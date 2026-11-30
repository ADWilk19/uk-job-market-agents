"""Tests for structural validation of analytical CSV reports."""

import pytest
from pydantic import ValidationError

from uk_job_market_agents.analytics.analytical_dataset import (
    AnalyticalSampleSummary,
)
from uk_job_market_agents.analytics.analytical_report import (
    AnalyticalReport,
)
from uk_job_market_agents.analytics.analytical_report_csv import (
    write_analytical_report_csv,
)
from uk_job_market_agents.analytics.data_quality import (
    CoverageMetric,
)
from uk_job_market_agents.analytics.grouped_summary import (
    RoleFamilySummary,
)
from uk_job_market_agents.analytics.batch_summary import BatchSummary
from uk_job_market_agents.analytics.batch_output import (
    write_batch_summary_csv,
)
from uk_job_market_agents.models.job_posting import RoleFamily
from uk_job_market_agents.visualisation.report_reader import (
    BATCH_COLUMNS,
    read_batch_summary,
    read_csv_rows,
    read_analytical_report,
    read_visualisation_reports,
)


COLUMNS = ("total", "processed")


def test_reads_csv_and_preserves_strings(tmp_path):
    path = tmp_path / "report.csv"
    path.write_text(
        "total,processed\n6,4\n",
        encoding="utf-8",
    )

    rows = read_csv_rows(
        path,
        expected_columns=COLUMNS,
    )

    assert rows == [
        {"total": "6", "processed": "4"}
    ]


@pytest.mark.parametrize(
    "header",
    [
        "total",
        "total,processed,unexpected",
        "processed,total",
        "total,completed",
    ],
)
def test_rejects_unexpected_schema(tmp_path, header):
    path = tmp_path / "report.csv"
    path.write_text(
        f"{header}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Unexpected CSV schema"):
        read_csv_rows(
            path,
            expected_columns=COLUMNS,
        )


@pytest.mark.parametrize(
    "row",
    [
        "6",
        "6,4,unexpected",
    ],
)
def test_rejects_malformed_rows(tmp_path, row):
    path = tmp_path / "report.csv"
    path.write_text(
        f"total,processed\n{row}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Malformed CSV row"):
        read_csv_rows(
            path,
            expected_columns=COLUMNS,
        )


def test_accepts_header_only_report(tmp_path):
    path = tmp_path / "report.csv"
    path.write_text(
        "total,processed\n",
        encoding="utf-8",
    )

    assert read_csv_rows(
        path,
        expected_columns=COLUMNS,
    ) == []


def test_preserves_empty_fields(tmp_path):
    path = tmp_path / "report.csv"
    path.write_text(
        "total,processed\n0,\n",
        encoding="utf-8",
    )

    assert read_csv_rows(
        path,
        expected_columns=COLUMNS,
    ) == [
        {"total": "0", "processed": ""}
    ]


def test_rejects_empty_file(tmp_path):
    path = tmp_path / "report.csv"
    path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="Unexpected CSV schema"):
        read_csv_rows(
            path,
            expected_columns=COLUMNS,
        )


@pytest.mark.parametrize(
    "summary",
    [
        BatchSummary(
            total=6,
            processed=4,
            review_required=1,
            failed=1,
        ),
        BatchSummary(
            total=0,
            processed=0,
            review_required=0,
            failed=0,
        ),
    ],
)
def test_batch_summary_round_trip(tmp_path, summary):
    path = tmp_path / "batch_summary.csv"

    with path.open(
        "w", encoding="utf-8", newline=""
    ) as file:
        write_batch_summary_csv(summary, file)

    assert read_batch_summary(path) == summary


@pytest.mark.parametrize(
    "row",
    [
        "7,4,1,1,0.666667,0.166667,0.166667",
        "6,-1,6,1,0.000000,1.000000,0.166667",
        "invalid,4,1,1,0.666667,0.166667,0.166667",
    ],
)
def test_rejects_invalid_batch_counts(tmp_path, row):
    path = tmp_path / "batch_summary.csv"

    path.write_text(
        ",".join(BATCH_COLUMNS) + "\n" + row + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValidationError):
        read_batch_summary(path)


@pytest.mark.parametrize(
    "field",
    [
        "processed_rate",
        "review_rate",
        "failure_rate",
    ],
)
def test_rejects_inconsistent_batch_rates(tmp_path, field):
    path = tmp_path / "batch_summary.csv"

    values = [
        "6", "4", "1", "1",
        "0.666667", "0.166667", "0.166667",
    ]

    values[BATCH_COLUMNS.index(field)] = "0.500000"

    path.write_text(
        ",".join(BATCH_COLUMNS) + "\n"
        + ",".join(values) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError, match=f"Inconsistent {field}"
    ):
        read_batch_summary(path)


@pytest.mark.parametrize("row_count", [0, 2])
def test_requires_exactly_one_batch_row(tmp_path, row_count):
    path = tmp_path / "batch_summary.csv"

    row = "6,4,1,1,0.666667,0.166667,0.166667\n"

    path.write_text(
        ",".join(BATCH_COLUMNS) + "\n" + row * row_count,
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError, match="exactly one data row"
    ):
        read_batch_summary(path)


@pytest.mark.parametrize(
    "total,role_count,salary_count,grouped_salary_count",
    [
        (6, 4, 1, 1),
        (6, 4, 2, 1),
        (6, 0, 0, 0),
        (0, 0, 0, 0),
    ],
)
def test_analytical_report_round_trip(
    tmp_path,
    total,
    role_count,
    salary_count,
    grouped_salary_count,
):
    report = AnalyticalReport(
        samples=AnalyticalSampleSummary(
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
        ),
        groups=[
            RoleFamilySummary(
                role_family=RoleFamily("data_engineering"),
                role_count=role_count,
                verified_salary_count=grouped_salary_count,
            )
        ] if role_count else [],
    )

    samples_path = tmp_path / "analytical_samples.csv"
    groups_path = tmp_path / "role_family_summary.csv"

    write_analytical_report_csv(
        report,
        samples_path,
        groups_path,
    )

    assert read_analytical_report(
        samples_path,
        groups_path,
    ) == report


@pytest.mark.parametrize(
    "total,role_count,salary_count,error",
    [
        (7, 4, 1, "Batch and analytical totals must match"),
        (6, 5, 1, "Role eligibility cannot exceed processed count"),
        (6, 4, 5, "Salary eligibility cannot exceed processed count"),
    ],
)
def test_rejects_inconsistent_report_populations(
    tmp_path,
    total,
    role_count,
    salary_count,
    error,
):
    batch = BatchSummary(
        total=6,
        processed=4,
        review_required=1,
        failed=1,
    )

    with (tmp_path / "batch_summary.csv").open(
        "w", encoding="utf-8", newline=""
    ) as file:
        write_batch_summary_csv(batch, file)

    report = AnalyticalReport(
        samples=AnalyticalSampleSummary(
            total=total,
            role_eligible=CoverageMetric(
                populated=role_count,
                total=total,
                rate=role_count / total,
            ),
            salary_eligible=CoverageMetric(
                populated=salary_count,
                total=total,
                rate=salary_count / total,
            ),
        ),
        groups=[
            RoleFamilySummary(
                role_family=RoleFamily("data_engineering"),
                role_count=role_count,
                verified_salary_count=min(
                    role_count, salary_count
                ),
            )
        ],
    )

    write_analytical_report_csv(
        report,
        tmp_path / "analytical_samples.csv",
        tmp_path / "role_family_summary.csv",
    )

    with pytest.raises(ValueError, match=error):
        read_visualisation_reports(tmp_path)


@pytest.mark.parametrize(
    "filename,content",
    [
        (
            "analytical_samples.csv",
            "total,role_eligible,role_eligible_rate,"
            "salary_eligible,salary_eligible_rate\n"
            "6,4,0.5,1,0.16666666666666666\n",
        ),
        (
            "role_family_summary.csv",
            "role_family,role_count,verified_salary_count,"
            "verified_salary_rate\n"
            "data_engineering,4,1,0.5\n",
        ),
    ],
)
def test_rejects_inconsistent_analytical_rates(
    tmp_path,
    filename,
    content,
):
    samples_path = tmp_path / "analytical_samples.csv"
    groups_path = tmp_path / "role_family_summary.csv"

    samples_path.write_text(
        "total,role_eligible,role_eligible_rate,"
        "salary_eligible,salary_eligible_rate\n"
        "6,4,0.6666666666666666,1,0.16666666666666666\n",
        encoding="utf-8",
    )

    groups_path.write_text(
        "role_family,role_count,verified_salary_count,"
        "verified_salary_rate\n"
        "data_engineering,4,1,0.25\n",
        encoding="utf-8",
    )

    (tmp_path / filename).write_text(
        content,
        encoding="utf-8",
    )

    with pytest.raises(
        ValidationError,
        match="Rate must equal populated / total",
    ):
        read_analytical_report(samples_path, groups_path)


@pytest.mark.parametrize("processed", [4, 5])
def test_independent_eligibility_union_must_fit_processed(tmp_path, processed):
    # Four roles plus two salaries, with only one salary inside the role groups:
    # the union is five, not max(4, 2) or 4 + 2.
    with (tmp_path / "batch_summary.csv").open("w", newline="") as file:
        write_batch_summary_csv(BatchSummary(
            total=6, processed=processed, review_required=6-processed, failed=0,
        ), file)
    report = AnalyticalReport(
        samples=AnalyticalSampleSummary(
            total=6,
            role_eligible=CoverageMetric(populated=4, total=6, rate=4/6),
            salary_eligible=CoverageMetric(populated=2, total=6, rate=2/6),
        ),
        groups=[RoleFamilySummary(role_family="data_engineering", role_count=4, verified_salary_count=1)],
    )
    write_analytical_report_csv(report, tmp_path / "analytical_samples.csv", tmp_path / "role_family_summary.csv")
    if processed == 4:
        with pytest.raises(ValueError, match="Combined eligibility"):
            read_visualisation_reports(tmp_path)
    else:
        assert read_visualisation_reports(tmp_path)[1] == report


def test_rejects_unterminated_quoted_csv_field(tmp_path):
    import csv
    path = tmp_path / "report.csv"
    path.write_text('total,processed\n6,"4', encoding="utf-8")
    with pytest.raises(csv.Error):
        read_csv_rows(path, expected_columns=COLUMNS)
