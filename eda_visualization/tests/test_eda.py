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
    get_lowest_attendance_schools,
    load_cleaned_data,
)
from main import main  # noqa: E402
from visualize import (  # noqa: E402
    create_attendance_heatmap,
    create_attendance_trend,
    create_enrollment_report,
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


if __name__ == "__main__":
    unittest.main()
