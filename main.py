
import csv
import random
from pathlib import Path
from datetime import date, timedelta

try:
    from fastapi import FastAPI, HTTPException
except ImportError:
    FastAPI = None
    HTTPException = Exception


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

ENROLLMENT_FILE = DATA_DIR / "sample_enrollment.csv"
PERFORMANCE_FILE = DATA_DIR / "sample_performance.csv"


# -------------------------------
# Enrollment data (existing task)
# -------------------------------

def generate_enrollment_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if ENROLLMENT_FILE.exists():
        return

    rng = random.Random(42)

    fields = [
        "student_id",
        "school_id",
        "enrollment_date",
        "grade",
        "gender",
        "category"
    ]

    grades = ["5", "6", "7", "8", "9", "10", "", "Invalid"]

    with open(ENROLLMENT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for i in range(1, 41):
            enrollment_date = date(2026, 1, 1) + timedelta(
                days=rng.randint(0, 300)
            )

            writer.writerow({
                "student_id": f"STU{i:03d}",
                "school_id": f"SCH{rng.randint(1, 8):03d}",
                "enrollment_date": enrollment_date.isoformat(),
                "grade": rng.choice(grades),
                "gender": rng.choice(["Male", "Female"]),
                "category": rng.choice(
                    ["General", "OBC", "SC", "ST"]
                )
            })


# -------------------------------
# Student performance data
# -------------------------------

def generate_performance_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    rng = random.Random(123)

    fields = [
        "student_id",
        "school_id",
        "exam_name",
        "score",
        "max_score"
    ]

    exams = {
        "Unit Test": 50,
        "Midterm": 100,
        "Final": 100
    }

    with open(
        PERFORMANCE_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for student_number in range(1, 21):
            student_id = f"STU{student_number:03d}"
            school_id = f"SCH{((student_number - 1) % 8) + 1:03d}"

            # Each student has results for all three exams.
            for exam_name, max_score in exams.items():

                # Keep scores realistic and within valid limits.
                percentage = rng.randint(35, 98)
                score = round(max_score * percentage / 100, 2)

                writer.writerow({
                    "student_id": student_id,
                    "school_id": school_id,
                    "exam_name": exam_name,
                    "score": score,
                    "max_score": max_score
                })


# -------------------------------
# CSV loading and validation
# -------------------------------

def load_csv_data(file_path, required_columns):
    if not file_path.exists():
        raise FileNotFoundError(
            f"Data file not found: {file_path}"
        )

    with open(
        file_path,
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV file is empty or has no header.")

        missing_columns = set(required_columns) - set(reader.fieldnames)

        if missing_columns:
            raise ValueError(
                f"Missing columns: {', '.join(sorted(missing_columns))}"
            )

        return list(reader)


def load_enrollment_data():
    return load_csv_data(
        ENROLLMENT_FILE,
        [
            "student_id",
            "school_id",
            "enrollment_date",
            "grade",
            "gender",
            "category"
        ]
    )


def load_performance_data():
    records = load_csv_data(
        PERFORMANCE_FILE,
        [
            "student_id",
            "school_id",
            "exam_name",
            "score",
            "max_score"
        ]
    )

    for record in records:
        try:
            score = float(record["score"])
            max_score = float(record["max_score"])

            if max_score <= 0 or not 0 <= score <= max_score:
                raise ValueError("Invalid score values.")

        except (TypeError, ValueError) as error:
            raise ValueError(
                f"Invalid performance record: {record}"
            ) from error

    return records


# -------------------------------
# FastAPI application
# -------------------------------

generate_enrollment_data()
generate_performance_data()

app = FastAPI(
    title="Shiksha Sahyog API",
    description="Mock data service for rural education impact dashboard",
    version="1.0.0"
) if FastAPI else None


if app:

    @app.get("/")
    def home():
        return {
            "message": "Shiksha Sahyog API is running"
        }

    @app.get("/enrollment")
    def get_enrollment():
        try:
            records = load_enrollment_data()

            return {
                "total_records": len(records),
                "enrollment_data": records
            }

        except (FileNotFoundError, ValueError) as error:
            raise HTTPException(
                status_code=500,
                detail=str(error)
            )

    @app.get("/performance")
    def get_performance():
        try:
            records = load_performance_data()

            return {
                "total_records": len(records),
                "performance_data": records
            }

        except (FileNotFoundError, ValueError) as error:
            raise HTTPException(
                status_code=500,
                detail=str(error)
            )


if __name__ == "__main__":
    generate_enrollment_data()
    generate_performance_data()

    if app:
        import uvicorn
        uvicorn.run(app, host="127.0.0.1", port=8000)
    else:
        print("FastAPI is unavailable in this workspace.")
        print(f"Enrollment data: {ENROLLMENT_FILE}")
        print(f"Performance data: {PERFORMANCE_FILE}")
