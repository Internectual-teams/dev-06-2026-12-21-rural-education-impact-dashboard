
"""SD-063-W3-01: Generate Sample Enrollment Data"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path


DATA_DIR = Path(__file__).parent / "data"
CSV_FILE = DATA_DIR / "sample_enrollment.csv"

FIELDNAMES = [
    "student_id",
    "school_id",
    "enrollment_date",
    "grade",
    "gender",
    "category"
]


def generate_enrollment_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    random.seed(42)

    grades = ["1", "2", "3", "4", "5", "6", "7", "8"]
    genders = ["Male", "Female"]
    categories = ["General", "OBC", "SC", "ST", "EWS"]

    invalid_grades = ["", "N/A", "Unknown", "Grade X", "", "N/A"]

    start_date = date(2026, 1, 1)
    records = []

    for number in range(1, 41):
        enrollment_date = start_date + timedelta(
            days=random.randint(0, 300)
        )

        grade = random.choice(grades)

        if number <= len(invalid_grades):
            grade = invalid_grades[number - 1]

        record = {
            "student_id": f"STU{number:04d}",
            "school_id": f"SCH{random.randint(1, 10):03d}",
            "enrollment_date": enrollment_date.isoformat(),
            "grade": grade,
            "gender": random.choice(genders),
            "category": random.choice(categories)
        }

        records.append(record)

    with CSV_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(records)

    print(f"Generated {len(records)} student enrollment records.")
    print(f"CSV file saved at: {CSV_FILE}")

    return records


def load_enrollment_data():
    if not CSV_FILE.exists():
        generate_enrollment_data()

    try:
        with CSV_FILE.open("r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            if reader.fieldnames != FIELDNAMES:
                raise ValueError("CSV file contains incorrect columns.")

            return list(reader)

    except (OSError, csv.Error, ValueError) as error:
        raise RuntimeError(
            f"Unable to read enrollment data: {error}"
        ) from error


try:
    from fastapi import FastAPI, HTTPException
    import uvicorn

    app = FastAPI(
        title="Shiksha Sahyog API",
        description="Mock Student Enrollment Data Service",
        version="1.0.0"
    )

    @app.get("/")
    def home():
        return {
            "message": "Welcome to Shiksha Sahyog Enrollment API",
            "endpoint": "/enrollment",
            "documentation": "/docs"
        }

    @app.get("/enrollment")
    def get_enrollment():
        try:
            records = load_enrollment_data()
            return {
                "total_records": len(records),
                "enrollment_data": records
            }
        except RuntimeError as error:
            raise HTTPException(
                status_code=500,
                detail=str(error)
            )

except ImportError:
    app = None
    uvicorn = None


def main():
    generate_enrollment_data()

    if app is not None:
        uvicorn.run(app, host="127.0.0.1", port=8000)
    else:
        print("FastAPI is unavailable in this workspace.")
        print("CSV generation completed successfully.")


if __name__ == "__main__":
    main()
