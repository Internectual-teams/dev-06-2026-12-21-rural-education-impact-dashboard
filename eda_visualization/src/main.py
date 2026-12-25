"""CLI entrypoint for EDA & Visualization (tickets DA-0002-W5-01 through DA-0002-W5-04)."""

import argparse
import sys
from pathlib import Path
from typing import Dict, Optional, Sequence

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PACKAGE_ROOT.parent
DEFAULT_ENROLLMENT_PATH = REPO_ROOT / "data_analytics_pipeline" / "data" / "cleaned_enrollment.csv"
DEFAULT_ATTENDANCE_PATH = REPO_ROOT / "data_analytics_pipeline" / "data" / "cleaned_attendance.csv"
DEFAULT_PERFORMANCE_PATH = REPO_ROOT / "data_analytics_pipeline" / "data" / "cleaned_performance.csv"
DEFAULT_AGGREGATED_METRICS_PATH = REPO_ROOT / "data_analytics_pipeline" / "data" / "aggregated_metrics.csv"
DEFAULT_OUTPUT_DIR = PACKAGE_ROOT / "data"

try:
    from .explore import (
        AGGREGATED_METRICS_REQUIRED_COLUMNS,
        DEFAULT_EXPECTED_DAILY_HOURS,
        DEFAULT_PASS_THRESHOLD,
        compute_enrollment_stats,
        compute_monthly_attendance,
        compute_performance_stats,
        compute_school_category_comparison,
        filter_valid_aggregated_metrics,
        filter_valid_attendance,
        get_lowest_attendance_schools,
        get_school_attendance_summary,
        load_cleaned_data,
        load_csv,
        load_performance_data,
        merge_attendance_and_performance,
    )
    from .visualize import (
        append_performance_report,
        consolidate_final_report,
        create_aggregated_metrics_chart,
        create_attendance_heatmap,
        create_attendance_trend,
        create_attendance_vs_performance_scatter,
        create_enrollment_report,
        create_performance_distribution,
        create_school_category_chart,
        create_school_performance_comparison,
        generate_aggregated_only_report,
        generate_insight_report,
    )
except ImportError:
    from explore import (
        AGGREGATED_METRICS_REQUIRED_COLUMNS,
        DEFAULT_EXPECTED_DAILY_HOURS,
        DEFAULT_PASS_THRESHOLD,
        compute_enrollment_stats,
        compute_monthly_attendance,
        compute_performance_stats,
        compute_school_category_comparison,
        filter_valid_aggregated_metrics,
        filter_valid_attendance,
        get_lowest_attendance_schools,
        get_school_attendance_summary,
        load_cleaned_data,
        load_csv,
        load_performance_data,
        merge_attendance_and_performance,
    )
    from visualize import (
        append_performance_report,
        consolidate_final_report,
        create_aggregated_metrics_chart,
        create_attendance_heatmap,
        create_attendance_trend,
        create_attendance_vs_performance_scatter,
        create_enrollment_report,
        create_performance_distribution,
        create_school_category_chart,
        create_school_performance_comparison,
        generate_aggregated_only_report,
        generate_insight_report,
    )


def run_pipeline(
    enrollment_path: Path = DEFAULT_ENROLLMENT_PATH,
    attendance_path: Path = DEFAULT_ATTENDANCE_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    expected_daily_hours: float = DEFAULT_EXPECTED_DAILY_HOURS,
    top_n: int = 3,
    data_note: Optional[str] = None,
) -> Dict[str, Path]:
    """Load cleaned CSVs, compute insights, render charts, and save final_report.md."""
    enrollment_df, attendance_df = load_cleaned_data(enrollment_path, attendance_path)

    valid_attendance_count = int(len(filter_valid_attendance(attendance_df)))
    invalid_attendance_rows = int(len(attendance_df) - valid_attendance_count)

    enrollment_stats = compute_enrollment_stats(enrollment_df)
    monthly_attendance = compute_monthly_attendance(
        attendance_df,
        expected_daily_hours=expected_daily_hours,
    )
    school_summary = get_school_attendance_summary(monthly_attendance)
    lowest_schools = get_lowest_attendance_schools(monthly_attendance, top_n=top_n)

    out_dir = Path(output_dir)
    charts_dir = out_dir / "charts"
    report_path = out_dir / "final_report.md"

    enrollment_result = create_enrollment_report(enrollment_stats, output_dir=charts_dir)
    trend_chart_path = create_attendance_trend(monthly_attendance, output_dir=charts_dir)
    heatmap_chart_path = create_attendance_heatmap(monthly_attendance, output_dir=charts_dir)

    charts = {
        "enrollment_breakdown": enrollment_result["chart_path"],
        "attendance_trend": trend_chart_path,
        "attendance_heatmap": heatmap_chart_path,
    }
    metrics = {
        "enrollment": enrollment_stats,
        "monthly_attendance": monthly_attendance,
        "school_summary": school_summary,
        "lowest_schools": lowest_schools,
        "expected_daily_hours": expected_daily_hours,
        "top_n": top_n,
        "invalid_attendance_rows": invalid_attendance_rows,
        "data_note": data_note,
    }

    saved_report = generate_insight_report(charts, metrics, output_path=report_path)
    return {"report": saved_report, **charts}


def run_performance_pipeline(
    performance_path: Path = DEFAULT_PERFORMANCE_PATH,
    aggregated_metrics_path: Path = DEFAULT_AGGREGATED_METRICS_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    pass_threshold: float = DEFAULT_PASS_THRESHOLD,
    low_exams_n: int = 3,
    data_note: Optional[str] = None,
) -> Dict[str, Path]:
    """Load performance & aggregated metrics CSVs, render charts, and append to final_report.md."""
    performance_df, raw_metrics_df = load_performance_data(
        performance_path,
        aggregated_metrics_path,
    )
    agg_metrics_df = filter_valid_aggregated_metrics(raw_metrics_df)
    perf_stats = compute_performance_stats(
        performance_df,
        pass_threshold=pass_threshold,
        low_exams_n=low_exams_n,
    )
    school_comparison = merge_attendance_and_performance(
        performance_df,
        raw_metrics_df,
    )

    correlation: Optional[float] = None
    if (
        len(school_comparison) >= 2
        and school_comparison["avg_attendance_hours"].nunique() >= 2
        and school_comparison["avg_score_pct"].nunique() >= 2
    ):
        corr_val = school_comparison["avg_attendance_hours"].corr(
            school_comparison["avg_score_pct"]
        )
        if corr_val == corr_val:  # not NaN
            correlation = round(float(corr_val), 2)

    out_dir = Path(output_dir)
    charts_dir = out_dir / "charts"
    report_path = out_dir / "final_report.md"

    dist_chart = create_performance_distribution(perf_stats, output_dir=charts_dir)
    school_chart = create_school_performance_comparison(
        perf_stats["by_school"],
        output_dir=charts_dir,
        pass_threshold=pass_threshold,
    )
    scatter_chart = create_attendance_vs_performance_scatter(
        school_comparison,
        output_dir=charts_dir,
    )

    charts = {
        "performance_distribution": dist_chart,
        "school_performance_comparison": school_chart,
        "attendance_vs_performance": scatter_chart,
    }
    metrics = {
        "performance": perf_stats,
        "aggregated_metrics": agg_metrics_df,
        "school_comparison": school_comparison,
        "attendance_score_correlation": correlation,
        "data_note": data_note,
    }

    saved_report = append_performance_report(charts, metrics, output_path=report_path)
    return {"report": saved_report, **charts}


def run_aggregated_only_pipeline(
    aggregated_metrics_path: Path = DEFAULT_AGGREGATED_METRICS_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    data_note: Optional[str] = None,
) -> Dict[str, Path]:
    """Read aggregated_metrics.csv, generate overview charts, and compile final_report.md."""
    raw_metrics_df = load_csv(
        aggregated_metrics_path,
        AGGREGATED_METRICS_REQUIRED_COLUMNS,
        "Aggregated metrics CSV",
    )
    agg_metrics_df = filter_valid_aggregated_metrics(raw_metrics_df)
    category_col, category_df = compute_school_category_comparison(raw_metrics_df)

    out_dir = Path(output_dir)
    charts_dir = out_dir / "charts"
    report_path = out_dir / "final_report.md"

    overview_chart = create_aggregated_metrics_chart(agg_metrics_df, output_dir=charts_dir)
    outputs: Dict[str, Path] = {"aggregated_metrics_overview": overview_chart}
    category_chart: Optional[Path] = None
    if category_col and not category_df.empty:
        category_chart = create_school_category_chart(
            category_df,
            category_col=category_col,
            output_dir=charts_dir,
        )
        outputs["school_category_comparison"] = category_chart

    saved_report = generate_aggregated_only_report(
        agg_metrics_df=agg_metrics_df,
        chart_path=overview_chart,
        output_path=report_path,
        category_col=category_col,
        category_df=category_df,
        category_chart_path=category_chart,
        data_note=data_note,
    )
    return {"report": saved_report, **outputs}


def run_consolidate_pipeline(
    enrollment_path: Path = DEFAULT_ENROLLMENT_PATH,
    attendance_path: Path = DEFAULT_ATTENDANCE_PATH,
    performance_path: Path = DEFAULT_PERFORMANCE_PATH,
    aggregated_metrics_path: Path = DEFAULT_AGGREGATED_METRICS_PATH,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    expected_daily_hours: float = DEFAULT_EXPECTED_DAILY_HOURS,
    pass_threshold: float = DEFAULT_PASS_THRESHOLD,
    top_n: int = 3,
    low_exams_n: int = 3,
    data_note: Optional[str] = None,
) -> Dict[str, object]:
    """Build or consolidate all findings and charts into one deliverable final_report.md."""
    out_dir = Path(output_dir)
    charts_dir = out_dir / "charts"
    report_path = out_dir / "final_report.md"

    all_inputs_exist = all(
        Path(p).exists()
        for p in (enrollment_path, attendance_path, performance_path, aggregated_metrics_path)
    )
    outputs: Dict[str, object] = {}
    structured_metrics: Optional[Dict[str, object]] = None

    if all_inputs_exist:
        ea_outputs = run_pipeline(
            enrollment_path=enrollment_path,
            attendance_path=attendance_path,
            output_dir=out_dir,
            expected_daily_hours=expected_daily_hours,
            top_n=top_n,
            data_note=data_note,
        )
        perf_outputs = run_performance_pipeline(
            performance_path=performance_path,
            aggregated_metrics_path=aggregated_metrics_path,
            output_dir=out_dir,
            pass_threshold=pass_threshold,
            low_exams_n=low_exams_n,
            data_note=data_note,
        )
        outputs.update(ea_outputs)
        outputs.update(perf_outputs)

        # Build structured executive summary metrics from the fresh datasets.
        enrollment_df, attendance_df = load_cleaned_data(enrollment_path, attendance_path)
        perf_df, raw_metrics_df = load_performance_data(performance_path, aggregated_metrics_path)
        monthly_att = compute_monthly_attendance(attendance_df, expected_daily_hours=expected_daily_hours)
        school_comp = merge_attendance_and_performance(perf_df, raw_metrics_df)
        corr: Optional[float] = None
        if (
            len(school_comp) >= 2
            and school_comp["avg_attendance_hours"].nunique() >= 2
            and school_comp["avg_score_pct"].nunique() >= 2
        ):
            corr_val = school_comp["avg_attendance_hours"].corr(school_comp["avg_score_pct"])
            if corr_val == corr_val:
                corr = round(float(corr_val), 2)

        agg_metrics_df = filter_valid_aggregated_metrics(raw_metrics_df)
        overview_chart = create_aggregated_metrics_chart(agg_metrics_df, output_dir=charts_dir)
        outputs["aggregated_metrics_overview"] = overview_chart

        category_col, category_df = compute_school_category_comparison(raw_metrics_df)
        category_chart: Optional[Path] = None
        if category_col and not category_df.empty:
            category_chart = create_school_category_chart(
                category_df,
                category_col=category_col,
                output_dir=charts_dir,
            )
            outputs["school_category_comparison"] = category_chart

        structured_metrics = {
            "enrollment": compute_enrollment_stats(enrollment_df),
            "monthly_attendance": monthly_att,
            "school_summary": get_school_attendance_summary(monthly_att),
            "lowest_schools": get_lowest_attendance_schools(monthly_att, top_n=top_n),
            "performance": compute_performance_stats(perf_df, pass_threshold=pass_threshold, low_exams_n=low_exams_n),
            "aggregated_metrics": agg_metrics_df,
            "attendance_score_correlation": corr,
            "school_category_col": category_col,
            "school_category_df": category_df,
            "school_category_chart_path": category_chart,
        }

    consolidated_path, missing_charts = consolidate_final_report(
        report_path=report_path,
        charts_dir=charts_dir,
        structured_metrics=structured_metrics,
        data_note=data_note,
    )
    outputs["report"] = consolidated_path
    if missing_charts:
        outputs["missing_charts"] = missing_charts
    return outputs


def build_parser() -> argparse.ArgumentParser:
    """Create the command-line argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Generate enrollment, attendance, and performance insights, charts, "
            "and a consolidated final_report.md from cleaned CSV files."
        )
    )
    parser.add_argument(
        "--mode",
        choices=("auto", "enrollment-attendance", "performance", "aggregated", "all", "consolidate"),
        default="auto",
        help="Which analysis workflow to execute (default: auto)",
    )
    parser.add_argument(
        "--enrollment",
        type=Path,
        default=None,
        help="Path to cleaned_enrollment.csv",
    )
    parser.add_argument(
        "--attendance",
        type=Path,
        default=None,
        help="Path to cleaned_attendance.csv",
    )
    parser.add_argument(
        "--performance",
        type=Path,
        default=None,
        help="Path to cleaned_performance.csv",
    )
    parser.add_argument(
        "--aggregated-metrics",
        type=Path,
        default=None,
        help="Path to aggregated_metrics.csv",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory where final_report.md and charts/ will be saved",
    )
    parser.add_argument(
        "--expected-hours",
        type=float,
        default=DEFAULT_EXPECTED_DAILY_HOURS,
        help="Expected daily attended hours used to compute attendance rate (default: 8.0)",
    )
    parser.add_argument(
        "--pass-threshold",
        type=float,
        default=DEFAULT_PASS_THRESHOLD,
        help="Percentage score threshold to count as passing (default: 40.0)",
    )
    parser.add_argument(
        "--top-n",
        type=int,
        default=3,
        help="Number of lowest-attendance schools to list in the summary table (default: 3)",
    )
    parser.add_argument(
        "--low-exams-n",
        type=int,
        default=3,
        help="Number of lowest-scoring exams/subjects to list in the summary table (default: 3)",
    )
    parser.add_argument(
        "--data-note",
        type=str,
        default=None,
        help="Optional note banner displayed in final_report.md",
    )
    return parser


def _resolve_mode(args: argparse.Namespace) -> str:
    """Determine which pipeline workflow(s) to run from CLI arguments."""
    if args.mode != "auto":
        return args.mode

    has_ea_args = args.enrollment is not None or args.attendance is not None
    has_perf_args = args.performance is not None or args.aggregated_metrics is not None

    if has_ea_args and has_perf_args:
        return "consolidate"
    if args.aggregated_metrics is not None and args.performance is None:
        return "aggregated"
    if has_perf_args:
        return "performance"
    if has_ea_args:
        return "enrollment-attendance"

    has_default_ea = DEFAULT_ENROLLMENT_PATH.exists() and DEFAULT_ATTENDANCE_PATH.exists()
    has_default_perf = DEFAULT_PERFORMANCE_PATH.exists() and DEFAULT_AGGREGATED_METRICS_PATH.exists()
    if has_default_ea and has_default_perf:
        return "consolidate"
    if has_default_perf:
        return "performance"
    if DEFAULT_AGGREGATED_METRICS_PATH.exists():
        return "aggregated"
    if (Path(args.output_dir) / "final_report.md").exists() and not has_default_ea:
        return "consolidate"
    return "enrollment-attendance"


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Parse CLI arguments and run the requested EDA & Visualization workflow(s)."""
    args = build_parser().parse_args(argv)
    mode = _resolve_mode(args)
    outputs: Dict[str, object] = {}

    try:
        if mode in ("all", "consolidate"):
            outputs = run_consolidate_pipeline(
                enrollment_path=args.enrollment or DEFAULT_ENROLLMENT_PATH,
                attendance_path=args.attendance or DEFAULT_ATTENDANCE_PATH,
                performance_path=args.performance or DEFAULT_PERFORMANCE_PATH,
                aggregated_metrics_path=args.aggregated_metrics or DEFAULT_AGGREGATED_METRICS_PATH,
                output_dir=args.output_dir,
                expected_daily_hours=args.expected_hours,
                pass_threshold=args.pass_threshold,
                top_n=args.top_n,
                low_exams_n=args.low_exams_n,
                data_note=args.data_note,
            )
        elif mode == "enrollment-attendance":
            outputs = run_pipeline(
                enrollment_path=args.enrollment or DEFAULT_ENROLLMENT_PATH,
                attendance_path=args.attendance or DEFAULT_ATTENDANCE_PATH,
                output_dir=args.output_dir,
                expected_daily_hours=args.expected_hours,
                top_n=args.top_n,
                data_note=args.data_note,
            )
        elif mode == "aggregated":
            outputs = run_aggregated_only_pipeline(
                aggregated_metrics_path=args.aggregated_metrics or DEFAULT_AGGREGATED_METRICS_PATH,
                output_dir=args.output_dir,
                data_note=args.data_note,
            )
        elif mode == "performance":
            outputs = run_performance_pipeline(
                performance_path=args.performance or DEFAULT_PERFORMANCE_PATH,
                aggregated_metrics_path=args.aggregated_metrics or DEFAULT_AGGREGATED_METRICS_PATH,
                output_dir=args.output_dir,
                pass_threshold=args.pass_threshold,
                low_exams_n=args.low_exams_n,
                data_note=args.data_note,
            )
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("EDA & Visualization report generated successfully:")
    for label, value in outputs.items():
        if label == "missing_charts":
            print(f"  - warning (missing charts): {', '.join(value)}")
        else:
            print(f"  - {label}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
