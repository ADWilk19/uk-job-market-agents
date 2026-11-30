"""Read published analytical CSV reports for visualisation."""

import csv
from pathlib import Path

from uk_job_market_agents.analytics.analytical_dataset import (
    AnalyticalSampleSummary,
)
from uk_job_market_agents.analytics.analytical_report import (
    AnalyticalReport,
)
from uk_job_market_agents.analytics.analytical_report_csv import (
    SAMPLE_COLUMNS,
    GROUP_COLUMNS,
)
from uk_job_market_agents.analytics.batch_summary import BatchSummary
from uk_job_market_agents.analytics.data_quality import (
    CoverageMetric,
)
from uk_job_market_agents.analytics.grouped_summary import (
    RoleFamilySummary,
)

BATCH_COLUMNS = (
    "total",
    "processed",
    "review_required",
    "failed",
    "processed_rate",
    "review_rate",
    "failure_rate",
)

def read_csv_rows(
    path: Path,
    *,
    expected_columns: tuple[str, ...],
) -> list[dict[str, str]]:
    """Read CSV rows and enforce the expected column schema."""

    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, strict=True)

        if tuple(reader.fieldnames or ()) != expected_columns:
            raise ValueError(
                f"Unexpected CSV schema in {path.name}: "
                f"expected {expected_columns}, "
                f"received {reader.fieldnames}"
            )

        rows = []

        for row in reader:
            if None in row or any(
                value is None for value in row.values()
            ):
                raise ValueError(
                    f"Malformed CSV row in {path.name} "
                    f"at line {reader.line_num}"
                )

            rows.append(row)

    return rows


def read_single_row(
    path: Path,
    *,
    expected_columns: tuple[str, ...],
) -> dict[str, str]:
    """Read a report that must contain exactly one data row."""

    rows = read_csv_rows(
        path,
        expected_columns=expected_columns,
    )

    if len(rows) != 1:
        raise ValueError(
            f"{path.name} must contain exactly one data row"
        )

    return rows[0]


def read_batch_summary(path: Path) -> BatchSummary:
    """Reconstruct and validate a published batch summary."""

    row = read_single_row(
        path,
        expected_columns=BATCH_COLUMNS,
    )

    summary = BatchSummary(
        total=row["total"],
        processed=row["processed"],
        review_required=row["review_required"],
        failed=row["failed"],
    )

    for field in (
        "processed_rate",
        "review_rate",
        "failure_rate",
    ):
        expected = f"{getattr(summary, field):.6f}"

        if row[field] != expected:
            raise ValueError(
                f"Inconsistent {field} in {path.name}: "
                f"expected {expected}, received {row[field]}"
            )

    return summary


def _parse_optional_rate(value: str) -> float | None:
    """Preserve undefined rates during CSV deserialization."""
    return float(value) if value != "" else None


def read_analytical_samples(
    path: Path,
) -> AnalyticalSampleSummary:
    """Reconstruct published analytical eligibility metrics."""

    row = read_single_row(
        path,
        expected_columns=tuple(SAMPLE_COLUMNS),
    )

    total = int(row["total"])

    return AnalyticalSampleSummary(
        total=total,
        role_eligible=CoverageMetric(
            populated=row["role_eligible"],
            total=total,
            rate=_parse_optional_rate(
                row["role_eligible_rate"]
            ),
        ),
        salary_eligible=CoverageMetric(
            populated=row["salary_eligible"],
            total=total,
            rate=_parse_optional_rate(
                row["salary_eligible_rate"]
            ),
        ),
    )


def read_role_family_summary(
    path: Path,
) -> list[RoleFamilySummary]:
    """Reconstruct published role-family summaries."""

    rows = read_csv_rows(
        path,
        expected_columns=tuple(GROUP_COLUMNS),
    )

    groups = []

    for row in rows:
        group = RoleFamilySummary(
            role_family=row["role_family"],
            role_count=row["role_count"],
            verified_salary_count=row["verified_salary_count"],
        )

        CoverageMetric(
            populated=group.verified_salary_count,
            total=group.role_count,
            rate=_parse_optional_rate(
                row["verified_salary_rate"]
            ),
        )

        groups.append(group)

    return groups


def read_analytical_report(
    samples_path: Path,
    groups_path: Path,
) -> AnalyticalReport:
    """Reconstruct and reconcile published analytical reports."""

    return AnalyticalReport(
        samples=read_analytical_samples(samples_path),
        groups=read_role_family_summary(groups_path),
    )


def read_visualisation_reports(
    directory: Path,
) -> tuple[BatchSummary, AnalyticalReport]:
    """Read and reconcile reports for downstream visualisation."""

    batch = read_batch_summary(
        directory / "batch_summary.csv"
    )

    report = read_analytical_report(
        directory / "analytical_samples.csv",
        directory / "role_family_summary.csv",
    )

    if batch.total != report.samples.total:
        raise ValueError(
            "Batch and analytical totals must match"
        )

    if report.samples.role_eligible.populated > batch.processed:
        raise ValueError(
            "Role eligibility cannot exceed processed count"
        )

    if report.samples.salary_eligible.populated > batch.processed:
        raise ValueError(
            "Salary eligibility cannot exceed processed count"
        )

    # Grouped salaries are the intersection of role and salary eligibility.
    # Both populations can independently fit while their union cannot.
    grouped_salaries = sum(group.verified_salary_count for group in report.groups)
    eligible_union = (
        report.samples.role_eligible.populated
        + report.samples.salary_eligible.populated
        - grouped_salaries
    )
    if eligible_union > batch.processed:
        raise ValueError("Combined eligibility cannot exceed processed count")

    return batch, report
