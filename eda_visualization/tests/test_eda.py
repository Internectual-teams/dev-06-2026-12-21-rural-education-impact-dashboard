"""Unit and end-to-end tests for eda_visualization (ticket DA-0002-W5-01)."""

import re
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from explore import (  # noqa: E402
    compute_enrollment_stats,
    compute_monthly_attendance,
    compute_performance_stats,
    compute_school_category_comparison,
    filter_valid_aggregated_metrics,
    get_lowest_attendance_schools,
    load_cleaned_data,
    load_performance_data,
    merge_attendance_and_performance,
)
from main import main  # noqa: E402
from visualize import (  # noqa: E402
    PERFORMANCE_SECTION_START,
    consolidate_final_report,
    create_attendance_heatmap,
    create_attendance_trend,
    create_attendance_vs_performance_scatter,
    create_enrollment_report,
    create_performance_distribution,
    create_school_performance_comparison,
)


def _write_sample_csvs(base_dir: Path):
    enrollment_path = base_dir / "cleaned_enrollment.csv"
    attendance_path = base_dir / "cleaned_attendance.csv"

    enrollment_path.write_text(
        "\n".join(
            [
                "student_id,school_id,enrollment_date,grade,gender,category",
                "S001,SCH01,2023-01-15,5,Male,General",
                "S002,SCH01,2023-01-16,10,Female,SC",
                "S003,SCH02,2023-01-17,5,Female,OBC",
                "S004,SCH03,2023-01-18,6,Male,ST",
                "S005,SCH04,2023-01-19,6,,General",
                "S005,SCH04,2023-01-20,6,Female,General",
            ]
        ),
        encoding="utf-8",
    )

    attendance_path.write_text(
        "\n".join(
            [
                "student_id,school_id,attendance_date,attended_hours",
                "S001,SCH01,2023-01-10,8",
                "S002,SCH01,2023-01-11,6",
                "S001,SCH01,2023-02-10,10",
                "S003,SCH02,2023-01-10,4",
                "S003,SCH02,2023-02-10,4",
                "S004,SCH03,2023-01-10,2",
                "S004,SCH03,2023-02-10,6",
                "S005,SCH04,2023-01-10,6",
                "S005,SCH04,bad-date,5",
            ]
        ),
        encoding="utf-8",
    )
    return enrollment_path, attendance_path


def _write_sample_performance_csvs(base_dir: Path):
    performance_path = base_dir / "cleaned_performance.csv"
    metrics_path = base_dir / "aggregated_metrics.csv"

    performance_path.write_text(
        "\n".join(
            [
                "student_id,school_id,exam_name,score,max_score",
                "S001,SCH01,Math,85,100",
                "S001,SCH01,Science,40,50",
                "S002,SCH01,Math,70,100",
                "S003,SCH02,Math,35,100",
                "S003,SCH02,English,30,100",
                "S004,SCH03,Science,25,50",
                "S004,SCH03,English,20,100",
                "S005,SCH04,History,65,100",
                "S005,SCH04,Math,110,100",
                "S006,SCH04,History,-5,100",
                "S006,SCH04,Science,40,0",
            ]
        ),
        encoding="utf-8",
    )

    metrics_path.write_text(
        "\n".join(
            [
                "school_id,avg_attendance_hours,pass_rate,enrollment_count",
                " SCH01 ,7.0,0.90,150",
                "SCH02,5.0,0.50,120",
                "SCH03,4.0,0.45,100",
                "SCH04,6.2,0.80,110",
            ]
        ),
        encoding="utf-8",
    )
    return performance_path, metrics_path


class TestEdaVisualization(unittest.TestCase):
    def test_load_cleaned_data_missing_file_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                load_cleaned_data(tmp_path / "missing.csv", tmp_path / "also_missing.csv")

    def test_load_cleaned_data_missing_column_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bad_enroll = tmp_path / "cleaned_enrollment.csv"
            good_att = tmp_path / "cleaned_attendance.csv"
            bad_enroll.write_text("student_id,school_id\nS001,SCH01\n", encoding="utf-8")
            good_att.write_text(
                "student_id,school_id,attendance_date,attended_hours\nS001,SCH01,2023-01-10,6\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_cleaned_data(bad_enroll, good_att)

    def test_compute_enrollment_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            enrollment_path, attendance_path = _write_sample_csvs(Path(tmp))
            enrollment_df, _ = load_cleaned_data(enrollment_path, attendance_path)
            stats = compute_enrollment_stats(enrollment_df)

            self.assertEqual(stats["total_enrollments"], 6)
            self.assertEqual(stats["unique_students"], 5)
            self.assertEqual(stats["duplicate_student_rows"], 1)
            self.assertEqual(stats["school_count"], 4)

            # Grade sorted numerically: 5, 6, 10 (not 10, 5, 6)
            self.assertEqual(stats["by_grade"]["grade"].tolist(), ["5", "6", "10"])
            self.assertEqual(stats["by_grade"]["count"].tolist(), [2, 3, 1])

            gender_map = dict(zip(stats["by_gender"]["gender"], stats["by_gender"]["count"]))
            self.assertEqual(gender_map, {"Female": 3, "Male": 2, "Unknown": 1})

            cat_map = dict(zip(stats["by_category"]["category"], stats["by_category"]["count"]))
            self.assertEqual(cat_map, {"General": 3, "OBC": 1, "SC": 1, "ST": 1})

    def test_compute_monthly_attendance_and_lowest_schools(self):
        with tempfile.TemporaryDirectory() as tmp:
            enrollment_path, attendance_path = _write_sample_csvs(Path(tmp))
            _, attendance_df = load_cleaned_data(enrollment_path, attendance_path)
            monthly = compute_monthly_attendance(attendance_df, expected_daily_hours=8.0)

            # SCH01 2023-01: avg(8,6)=7.0 hrs, avg(100%,75%)=87.5%
            sch01_jan = monthly[
                (monthly["school_id"] == "SCH01") & (monthly["year_month"] == "2023-01")
            ].iloc[0]
            self.assertAlmostEqual(sch01_jan["avg_attended_hours"], 7.0)
            self.assertAlmostEqual(sch01_jan["avg_attendance_rate"], 87.5)

            # SCH01 2023-02: attended_hours=10 capped at 100% rate
            sch01_feb = monthly[
                (monthly["school_id"] == "SCH01") & (monthly["year_month"] == "2023-02")
            ].iloc[0]
            self.assertAlmostEqual(sch01_feb["avg_attended_hours"], 10.0)
            self.assertAlmostEqual(sch01_feb["avg_attendance_rate"], 100.0)

            # Bad date row was excluded, so SCH04 has only 1 valid record
            sch04_jan = monthly[
                (monthly["school_id"] == "SCH04") & (monthly["year_month"] == "2023-01")
            ].iloc[0]
            self.assertEqual(int(sch04_jan["record_count"]), 1)

            # Lowest 3 schools: SCH02 (50%), SCH03 (50%), SCH04 (75%)
            lowest = get_lowest_attendance_schools(monthly, top_n=3)
            self.assertEqual(lowest["school_id"].tolist(), ["SCH02", "SCH03", "SCH04"])
            self.assertEqual(lowest["avg_monthly_attendance_rate"].tolist(), [50.0, 50.0, 75.0])

    def test_empty_attendance_and_fewer_than_three_schools(self):
        empty_att = pd.DataFrame(
            columns=["student_id", "school_id", "attendance_date", "attended_hours"]
        )
        monthly_empty = compute_monthly_attendance(empty_att)
        self.assertTrue(monthly_empty.empty)
        self.assertTrue(get_lowest_attendance_schools(monthly_empty, top_n=3).empty)

        one_school = pd.DataFrame(
            [
                {
                    "student_id": "S001",
                    "school_id": "SCH01",
                    "attendance_date": "2023-03-01",
                    "attended_hours": 6,
                }
            ]
        )
        monthly_one = compute_monthly_attendance(one_school, expected_daily_hours=8.0)
        lowest_one = get_lowest_attendance_schools(monthly_one, top_n=3)
        self.assertEqual(len(lowest_one), 1)
        self.assertEqual(lowest_one.iloc[0]["school_id"], "SCH01")

    def test_visualizations_and_end_to_end_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            enrollment_path, attendance_path = _write_sample_csvs(tmp_path)
            out_dir = tmp_path / "out"

            # Direct visualization function checks (README interface compatibility)
            enrollment_df, attendance_df = load_cleaned_data(enrollment_path, attendance_path)
            enroll_res = create_enrollment_report(enrollment_df, output_dir=tmp_path / "direct")
            self.assertTrue(enroll_res["chart_path"].exists())
            self.assertGreater(enroll_res["chart_path"].stat().st_size, 0)

            monthly = compute_monthly_attendance(attendance_df)
            trend_path = create_attendance_trend(monthly, output_dir=tmp_path / "direct")
            heatmap_path = create_attendance_heatmap(attendance_df, output_dir=tmp_path / "direct")
            self.assertTrue(trend_path.exists())
            self.assertTrue(heatmap_path.exists())

            # Full CLI run
            exit_code = main(
                [
                    "--enrollment",
                    str(enrollment_path),
                    "--attendance",
                    str(attendance_path),
                    "--output-dir",
                    str(out_dir),
                    "--expected-hours",
                    "8",
                ]
            )
            self.assertEqual(exit_code, 0)

            report_path = out_dir / "final_report.md"
            self.assertTrue(report_path.exists())
            content = report_path.read_text(encoding="utf-8")

            for expected_section in (
                "Total Enrollments",
                "Enrollment by Grade",
                "Enrollment by Gender",
                "Enrollment by Category",
                "Average Monthly Attendance Rate per School",
                "Low-Attendance Schools",
                "SCH02",
                "SCH03",
                "SCH04",
            ):
                self.assertIn(expected_section, content)

            # Verify every embedded Markdown image link resolves to a real PNG file
            image_links = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", content)
            self.assertGreaterEqual(len(image_links), 2)
            for rel_link in image_links:
                img_path = report_path.parent / rel_link
                self.assertTrue(img_path.exists(), f"Broken image link: {rel_link}")
                self.assertGreater(img_path.stat().st_size, 0)

    def test_whitespace_ids_and_negative_hours_filtered(self):
        enrollment_df = pd.DataFrame(
            [
                {
                    "student_id": " S001 ",
                    "school_id": " SCH01 ",
                    "enrollment_date": "2023-01-01",
                    "grade": "5",
                    "gender": "Male",
                    "category": "General",
                },
                {
                    "student_id": "S001",
                    "school_id": "SCH01",
                    "enrollment_date": "2023-01-02",
                    "grade": "5",
                    "gender": "Male",
                    "category": "General",
                },
                {
                    "student_id": "S002",
                    "school_id": "   ",
                    "enrollment_date": "2023-01-03",
                    "grade": "6",
                    "gender": "Female",
                    "category": "SC",
                },
            ]
        )
        stats = compute_enrollment_stats(enrollment_df)
        self.assertEqual(stats["school_count"], 1)
        self.assertEqual(stats["unique_students"], 2)
        self.assertEqual(stats["duplicate_student_rows"], 1)

        attendance_df = pd.DataFrame(
            [
                {
                    "student_id": " S001 ",
                    "school_id": " SCH01 ",
                    "attendance_date": "2023-01-05",
                    "attended_hours": 6,
                },
                {
                    "student_id": "S002",
                    "school_id": "   ",
                    "attendance_date": "2023-01-05",
                    "attended_hours": 5,
                },
                {
                    "student_id": "S003",
                    "school_id": "SCH01",
                    "attendance_date": "2023-01-06",
                    "attended_hours": -2,
                },
            ]
        )
        monthly = compute_monthly_attendance(attendance_df, expected_daily_hours=8.0)
        self.assertEqual(len(monthly), 1)
        self.assertEqual(monthly.iloc[0]["school_id"], "SCH01")
        self.assertAlmostEqual(monthly.iloc[0]["avg_attended_hours"], 6.0)
        self.assertAlmostEqual(monthly.iloc[0]["avg_attendance_rate"], 75.0)
        self.assertEqual(int(monthly.iloc[0]["record_count"]), 1)

    def test_invalid_parameters_and_empty_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            e_path, a_path = _write_sample_csvs(tmp_path)
            self.assertEqual(
                main(
                    [
                        "--enrollment",
                        str(e_path),
                        "--attendance",
                        str(a_path),
                        "--output-dir",
                        str(tmp_path / "out"),
                        "--expected-hours",
                        "0",
                    ]
                ),
                1,
            )
            self.assertEqual(
                main(
                    [
                        "--enrollment",
                        str(e_path),
                        "--attendance",
                        str(a_path),
                        "--output-dir",
                        str(tmp_path / "out"),
                        "--top-n",
                        "0",
                    ]
                ),
                1,
            )

        empty_enroll = pd.DataFrame(
            columns=["student_id", "school_id", "enrollment_date", "grade", "gender", "category"]
        )
        self.assertEqual(compute_enrollment_stats(empty_enroll)["total_enrollments"], 0)

        empty_enroll = pd.DataFrame(
            columns=["student_id", "school_id", "enrollment_date", "grade", "gender", "category"]
        )
        self.assertEqual(compute_enrollment_stats(empty_enroll)["total_enrollments"], 0)

    def test_load_performance_data_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                load_performance_data(tmp_path / "p.csv", tmp_path / "m.csv")

            bad_p = tmp_path / "cleaned_performance.csv"
            good_m = tmp_path / "aggregated_metrics.csv"
            bad_p.write_text("student_id,score\nS001,80\n", encoding="utf-8")
            good_m.write_text(
                "school_id,avg_attendance_hours,pass_rate,enrollment_count\nSCH01,6.5,0.85,100\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_performance_data(bad_p, good_m)

    def test_compute_performance_stats_and_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            perf_path, metrics_path = _write_sample_performance_csvs(Path(tmp))
            perf_df, metrics_df = load_performance_data(perf_path, metrics_path)

            stats = compute_performance_stats(perf_df, pass_threshold=40.0, low_exams_n=3)
            # 3 invalid rows skipped: score=110>100, score=-5, max_score=0
            self.assertEqual(stats["total_records"], 8)
            self.assertEqual(stats["invalid_rows"], 3)
            self.assertEqual(stats["unique_students"], 5)
            # Passing records (>=40%): S001 Math(85), S001 Sci(80), S002 Math(70), S004 Sci(50), S005 Hist(65) -> 5/8 = 62.5%
            self.assertEqual(stats["passed_records"], 5)
            self.assertAlmostEqual(stats["record_pass_rate"], 62.5)
            # Passing students (avg >=40%): S001(82.5), S002(70), S005(65) -> 3/5 = 60.0%
            # S003 avg=(35+30)/2=32.5%, S004 avg=(50+20)/2=35%
            self.assertEqual(stats["passed_students"], 3)
            self.assertAlmostEqual(stats["student_pass_rate"], 60.0)

            # Lowest exam is English: avg(30, 20) = 25.0%
            self.assertEqual(stats["lowest_exams"].iloc[0]["exam_name"], "English")
            self.assertAlmostEqual(stats["lowest_exams"].iloc[0]["avg_score_pct"], 25.0)
            self.assertEqual(len(stats["lowest_exams"]), 3)

            # Aggregated metrics pass_rate 0.90 normalized to 90.0% and SCH01 trimmed
            valid_metrics = filter_valid_aggregated_metrics(metrics_df)
            sch01 = valid_metrics[valid_metrics["school_id"] == "SCH01"].iloc[0]
            self.assertAlmostEqual(sch01["pass_rate_pct"], 90.0)

            merged = merge_attendance_and_performance(perf_df, metrics_df)
            self.assertEqual(len(merged), 4)
            self.assertEqual(merged["school_id"].tolist(), ["SCH01", "SCH02", "SCH03", "SCH04"])

    def test_performance_charts_append_and_idempotency(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            e_path, a_path = _write_sample_csvs(tmp_path)
            p_path, m_path = _write_sample_performance_csvs(tmp_path)
            out_dir = tmp_path / "out"

            # Direct visualization interface check (README compatibility)
            perf_df, metrics_df = load_performance_data(p_path, m_path)
            dist_path = create_performance_distribution(perf_df, output_dir=tmp_path / "direct")
            stats = compute_performance_stats(perf_df)
            school_path = create_school_performance_comparison(
                stats["by_school"],
                output_dir=tmp_path / "direct",
            )
            merged = merge_attendance_and_performance(perf_df, metrics_df)
            scatter_path = create_attendance_vs_performance_scatter(
                merged,
                output_dir=tmp_path / "direct",
            )
            for path in (dist_path, school_path, scatter_path):
                self.assertTrue(path.exists())
                self.assertGreater(path.stat().st_size, 0)

            # Run Ticket 1 first, then append Ticket 2 twice to verify idempotency
            self.assertEqual(
                main(["--enrollment", str(e_path), "--attendance", str(a_path), "--output-dir", str(out_dir)]),
                0,
            )
            self.assertEqual(
                main(["--performance", str(p_path), "--aggregated-metrics", str(m_path), "--output-dir", str(out_dir)]),
                0,
            )
            self.assertEqual(
                main(["--performance", str(p_path), "--aggregated-metrics", str(m_path), "--output-dir", str(out_dir)]),
                0,
            )

            report_path = out_dir / "final_report.md"
            content = report_path.read_text(encoding="utf-8")

            # Earlier ticket section is preserved
            self.assertIn("Student Enrollment Analysis", content)
            self.assertIn("Monthly Attendance Analysis", content)

            # Performance section appended exactly once
            self.assertEqual(content.count(PERFORMANCE_SECTION_START), 1)
            for section in (
                "Student Performance Analysis",
                "Overall Pass Rate (Exam Records)",
                "Overall Pass Rate (Unique Students)",
                "Lowest-Scoring Exams / Subjects",
                "Average Performance by School",
                "Attendance Hours vs. Exam Score Correlation",
                "English",
            ):
                self.assertIn(section, content)

            # Every embedded image link resolves to a real PNG file
            image_links = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", content)
            self.assertEqual(len(image_links), 6)
            for rel_link in image_links:
                img_path = report_path.parent / rel_link
                self.assertTrue(img_path.exists(), f"Broken image link: {rel_link}")
                self.assertGreater(img_path.stat().st_size, 0)

    def test_performance_invalid_flags_and_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            p_path, m_path = _write_sample_performance_csvs(tmp_path)
            self.assertEqual(
                main(
                    [
                        "--performance",
                        str(p_path),
                        "--aggregated-metrics",
                        str(m_path),
                        "--output-dir",
                        str(tmp_path / "out"),
                        "--pass-threshold",
                        "0",
                    ]
                ),
                1,
            )
            self.assertEqual(
                main(
                    [
                        "--performance",
                        str(p_path),
                        "--aggregated-metrics",
                        str(m_path),
                        "--output-dir",
                        str(tmp_path / "out"),
                        "--low-exams-n",
                        "0",
                    ]
                ),
                1,
            )

        empty_perf = pd.DataFrame(
            columns=["student_id", "school_id", "exam_name", "score", "max_score"]
        )
        empty_metrics = pd.DataFrame(
            columns=["school_id", "avg_attendance_hours", "pass_rate", "enrollment_count"]
        )
        self.assertEqual(compute_performance_stats(empty_perf)["total_records"], 0)
        self.assertTrue(merge_attendance_and_performance(empty_perf, empty_metrics).empty)

    def test_consolidate_full_pipeline_and_idempotency(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            e_path, a_path = _write_sample_csvs(tmp_path)
            p_path, m_path = _write_sample_performance_csvs(tmp_path)
            out_dir = tmp_path / "out"

            # Full recalculation + consolidation with all 4 CSVs
            rc = main(
                [
                    "--mode",
                    "consolidate",
                    "--enrollment",
                    str(e_path),
                    "--attendance",
                    str(a_path),
                    "--performance",
                    str(p_path),
                    "--aggregated-metrics",
                    str(m_path),
                    "--output-dir",
                    str(out_dir),
                ]
            )
            self.assertEqual(rc, 0)

            report_path = out_dir / "final_report.md"
            first_pass = report_path.read_text(encoding="utf-8")

            for required in (
                "# Rural Education Impact Dashboard — Final Insight Report",
                "## Introduction",
                "## Executive Summary & Key Aggregated Metrics",
                "### Key School KPIs (`aggregated_metrics.csv`)",
                "## 1. Student Enrollment Analysis",
                "## 2. Monthly Attendance Analysis",
                "## 5. Student Performance Analysis",
                "## 6. Summary & Strategic Recommendations",
                "## Visualizations Index",
                "**1. Launch targeted attendance recovery programs:**",
                "**2. Strengthen academic remediation for weak subjects:**",
                "**3. Replicate high-performing school practices & track KPIs jointly:**",
                "`English`",
                "`SCH02`",
            ):
                self.assertIn(required, first_pass)

            # Re-running consolidate on the existing report (without CSVs) is idempotent
            _, missing = consolidate_final_report(
                report_path=report_path,
                charts_dir=out_dir / "charts",
            )
            self.assertEqual(missing, [])
            second_pass = report_path.read_text(encoding="utf-8")
            self.assertEqual(first_pass.count("## Introduction"), 1)
            self.assertEqual(second_pass.count("## Introduction"), 1)
            self.assertEqual(second_pass.count("## 1. Student Enrollment Analysis"), 1)
            self.assertEqual(second_pass.count("## 5. Student Performance Analysis"), 1)
            self.assertEqual(second_pass.count("## 6. Summary & Strategic Recommendations"), 1)
            self.assertEqual(second_pass.count("## Visualizations Index"), 1)

            # All 7 chart links resolve and are marked Included
            self.assertEqual(second_pass.count("| Included |"), 7)

    def test_consolidate_missing_report_and_missing_chart(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # Missing both CSVs and existing final_report.md -> clean error exit 1
            rc = main(["--mode", "consolidate", "--output-dir", str(tmp_path / "empty_out")])
            self.assertEqual(rc, 1)

            # Missing chart file is flagged cleanly without crashing
            out_dir = tmp_path / "out"
            e_path, a_path = _write_sample_csvs(tmp_path)
            p_path, m_path = _write_sample_performance_csvs(tmp_path)
            self.assertEqual(
                main(
                    [
                        "--enrollment",
                        str(e_path),
                        "--attendance",
                        str(a_path),
                        "--performance",
                        str(p_path),
                        "--aggregated-metrics",
                        str(m_path),
                        "--output-dir",
                        str(out_dir),
                    ]
                ),
                0,
            )
            (out_dir / "charts" / "attendance_heatmap.png").unlink()
            report_path, missing = consolidate_final_report(
                report_path=out_dir / "final_report.md",
                charts_dir=out_dir / "charts",
            )
            self.assertEqual(missing, ["attendance_heatmap.png"])
            self.assertIn("| Missing |", report_path.read_text(encoding="utf-8"))

    def test_aggregated_only_and_school_category_comparison(self):
        # Without a category column -> gracefully returns (None, empty)
        no_cat_df = pd.DataFrame(
            [
                {"school_id": "SCH01", "avg_attendance_hours": 6.5, "pass_rate": 0.85, "enrollment_count": 150},
            ]
        )
        col_none, empty_cat = compute_school_category_comparison(no_cat_df)
        self.assertIsNone(col_none)
        self.assertTrue(empty_cat.empty)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            cat_csv = tmp_path / "aggregated_metrics_with_category.csv"
            cat_csv.write_text(
                "\n".join(
                    [
                        "school_id,avg_attendance_hours,pass_rate,enrollment_count,school_category",
                        "SCH01,7.0,0.90,150,Semi-Urban",
                        "SCH02,5.0,0.60,120,Rural",
                        "SCH03,4.0,0.40,100,Rural",
                        "SCH04,6.4,0.80,140,Semi-Urban",
                    ]
                ),
                encoding="utf-8",
            )
            out_dir = tmp_path / "agg_out"

            # Passing only --aggregated-metrics auto-selects aggregated mode
            rc = main(["--aggregated-metrics", str(cat_csv), "--output-dir", str(out_dir)])
            self.assertEqual(rc, 0)

            report_path = out_dir / "final_report.md"
            content = report_path.read_text(encoding="utf-8")
            self.assertIn("School Category Performance Comparison", content)
            self.assertIn("Semi-Urban", content)
            self.assertIn("Rural", content)
            self.assertIn("85.00%", content)  # mean of 90% and 80%
            self.assertIn("50.00%", content)  # mean of 60% and 40%
            self.assertTrue((out_dir / "charts" / "aggregated_metrics_overview.png").exists())
            self.assertTrue((out_dir / "charts" / "school_category_comparison.png").exists())

            # Full 4-CSV consolidate mode with category column includes all 8 charts
            e_path, a_path = _write_sample_csvs(tmp_path)
            p_path, _ = _write_sample_performance_csvs(tmp_path)
            full_out = tmp_path / "full_out"
            rc_full = main(
                [
                    "--mode",
                    "consolidate",
                    "--enrollment",
                    str(e_path),
                    "--attendance",
                    str(a_path),
                    "--performance",
                    str(p_path),
                    "--aggregated-metrics",
                    str(cat_csv),
                    "--output-dir",
                    str(full_out),
                ]
            )
            self.assertEqual(rc_full, 0)
            full_text = (full_out / "final_report.md").read_text(encoding="utf-8")
            self.assertIn("School Category Performance Comparison", full_text)
            self.assertIn("school_category_comparison.png", full_text)
            self.assertEqual(full_text.count("| Included |"), 8)


if __name__ == "__main__":
    unittest.main()
