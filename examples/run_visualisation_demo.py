"""Generate interactive figures from the synthetic demonstration."""

from pathlib import Path

from uk_job_market_agents.visualisation.html_export import (
    export_visualisation_reports,
)


def main() -> None:
    report_dir = Path("data/processed/public_demo")

    paths = export_visualisation_reports(
        report_dir,
        report_dir / "visualisations",
        dataset_label="Synthetic demonstration",
    )

    for path in paths:
        print(f"{path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
