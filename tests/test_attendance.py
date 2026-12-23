
"""Tests for SD-063-W3-02 attendance data generation."""

import csv
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from main import (
    FIELDNAMES,
    generate_attendance_data,
    load_attendance_data,
)


class TestAttendanceData(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.temp_dir.name) / "sample_attendance.csv"

        self.reference_date = date(2026, 12, 23)

        generate_attendance_data(
            output_path=self.csv_path,
            reference_date=self.reference_date,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_csv_file_is_created(self):
        self.assertTrue(self.csv_path.exists())

    def test_csv_contains_required_columns(self):
        with self.csv_path.open(
            newline="", encoding="utf-8"
        ) as file:
            reader = csv.DictReader(file)
            self.assertEqual(reader.fieldnames, FIELDNAMES)

    def test_csv_contains_at_least_50_records(self):
        records = load_attendance_data(self.csv_path)
        self.assertGreaterEqual(len(records), 50)

    def test_attendance_dates_are_within_last_six_months(self):
        records = load_attendance_data(self.csv_path)

        start_date = self.reference_date - timedelta(days=183)

        for record in records:
            attendance_date = date.fromisoformat(
                record["attendance_date"]
            )

            self.assertGreaterEqual(attendance_date, start_date)
            self.assertLessEqual(
                attendance_date, self.reference_date
            )

    def test_attendance_spans_multiple_months(self):
        records = load_attendance_data(self.csv_path)

        months = {
            record["attendance_date"][:7]
            for record in records
        }

        self.assertGreaterEqual(len(months), 3)

    def test_attended_hours_are_valid(self):
        records = load_attendance_data(self.csv_path)

        for record in records:
            self.assertGreaterEqual(
                record["attended_hours"], 0
            )
            self.assertLessEqual(
                record["attended_hours"], 8
            )

    def test_student_and_school_ids_are_present(self):
        records = load_attendance_data(self.csv_path)

        for record in records:
            self.assertTrue(record["student_id"])
            self.assertTrue(record["school_id"])

    def test_missing_file_raises_error(self):
        missing_file = Path(self.temp_dir.name) / "missing.csv"

        with self.assertRaises(FileNotFoundError):
            load_attendance_data(missing_file)

    def test_invalid_attendance_hours_are_rejected(self):
        with self.csv_path.open(
            mode="w", newline="", encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file, fieldnames=FIELDNAMES
            )
            writer.writeheader()
            writer.writerow({
                "student_id": "STU001",
                "school_id": "SCH001",
                "attendance_date": "2026-12-01",
                "attended_hours": 12,
            })

        with self.assertRaises(ValueError):
            load_attendance_data(self.csv_path)


if __name__ == "__main__":
    unittest.main()
