
"""SD-063-W3-02: Generate Sample Attendance Data."""

import csv
import random
import calendar
from datetime import date, timedelta
from pathlib import Path
from typing import Optional


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_FILE = DATA_DIR / "sample_attendance.csv"

FIELDNAMES = [
    "student_id",
    "school_id",
    "attendance_date",
    "attended_hours",
]


def get_month_dates(start_date: date, end_date: date, rng: random.Random):
    """Generate one valid attendance date for each month in the date range."""
    dates = []
    current_month = date(start_date.year, start_date.month, 1)
    last_month = date(end_date.year, end_date.month, 1)

    while current_month <= last_month:
        last_day = calendar.monthrange(
            current_month.year, current_month.month
        )[1]

        first_day = (
            start_date.day
            if current_month.year == start_date.year
            and current_month.month == start_date.month
            else 1
        )

        final_day = (
            end_date.day
            if current_month.year == end_date.year
            and current_month.month == end_date.month
            else last_day
        )

        day = rng.randint(first_day, final_day)

        dates.append(
            date(current_month.year, current_month.month, day)
        )

        # Move to the next month.
        if current_month.month == 12:
            current_month = date(current_month.year + 1, 1, 1)
        else:
            current_month = date(
                current_month.year, current_month.month + 1, 1
            )

    return dates


def generate_attendance_data(
    output_path: Optional[Path] = None,
    reference_date: Optional[date] = None,
) -> int:
    """Generate realistic attendance records and save them to a CSV file."""

    rng = random.Random(42)

    if reference_date is None:
        reference_date = date.today()

    if output_path is None:
        output_path = DATA_FILE

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Generate dates covering the previous six months.
    end_date = reference_date
    start_date = end_date - timedelta(days=183)

    attendance_dates = get_month_dates(start_date, end_date, rng)

    records = []

    # Generate attendance records for 20 students.
    for student_number in range(1, 21):

        student_id = f"STU{student_number:03d}"

        # Assign each student to a school.
        school_number = ((student_number - 1) % 5) + 1
        school_id = f"SCH{school_number:03d}"

        for attendance_date in attendance_dates:

            # Zero hours represents an absent student.
            attended_hours = rng.choices(
                [0.0, 4.0, 4.5, 5.0, 5.5, 6.0],
                weights=[2, 4, 5, 6, 5, 3],
                k=1,
            )[0]

            records.append({
                "student_id": student_id,
                "school_id": school_id,
                "attendance_date": attendance_date.isoformat(),
                "attended_hours": attended_hours,
            })

    # Write attendance records to CSV.
    with output_path.open(
        mode="w", newline="", encoding="utf-8"
    ) as csv_file:

        writer = csv.DictWriter(
            csv_file,
            fieldnames=FIELDNAMES,
        )

        writer.writeheader()
        writer.writerows(records)

    return len(records)


def load_attendance_data(file_path: Optional[Path] = None) -> list:
    """Read attendance records from the CSV file."""

    if file_path is None:
        file_path = DATA_FILE

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Attendance file not found: {file_path}"
        )

    attendance_records = []

    with file_path.open(
        mode="r", newline="", encoding="utf-8"
    ) as csv_file:

        reader = csv.DictReader(csv_file)

        if reader.fieldnames is None or not all(
            field in reader.fieldnames for field in FIELDNAMES
        ):
            raise ValueError("Attendance CSV has missing columns.")

        for row in reader:
            try:
                attendance_date = date.fromisoformat(
                    row["attendance_date"]
                )
                attended_hours = float(row["attended_hours"])

                if not 0 <= attended_hours <= 8:
                    raise ValueError("Invalid attended hours.")

                if not row["student_id"] or not row["school_id"]:
                    raise ValueError("Missing student or school ID.")

                attendance_records.append({
                    "student_id": row["student_id"],
                    "school_id": row["school_id"],
                    "attendance_date": attendance_date.isoformat(),
                    "attended_hours": attended_hours,
                })

            except (ValueError, TypeError) as error:
                raise ValueError(
                    f"Invalid attendance record: {row}"
                ) from error

    return attendance_records


# FastAPI is optional for environments where it is not installed.
try:
    from fastapi import FastAPI, HTTPException

    app = FastAPI(
        title="Shiksha Sahyog Attendance API",
        description="Mock student attendance data service.",
        version="1.0.0",
    )

    @app.get("/attendance")
    def get_attendance():
        """Return all student attendance records as JSON."""

        try:
            return load_attendance_data()

        except FileNotFoundError as error:
            raise HTTPException(
                status_code=404,
                detail="Attendance data file not found.",
            ) from error

        except (ValueError, OSError) as error:
            raise HTTPException(
                status_code=500,
                detail="Unable to read attendance data.",
            ) from error

except ImportError:
    app = None


def main():
    """Generate the attendance CSV file."""

    total_records = generate_attendance_data()

    print("Attendance data generated successfully.")
    print(f"Total records: {total_records}")
    print(f"CSV location: {DATA_FILE}")

    if app is None:
        print("FastAPI is not installed in this workspace.")
        print("Install FastAPI and Uvicorn to run the API.")
    else:
        print("API endpoint: GET /attendance")
        print("Run using: uvicorn main:app --reload")


if __name__ == "__main__":
    main()
