
import csv
import random
import calendar
from pathlib import Path
from datetime import date, timedelta

try:
    from fastapi import FastAPI, HTTPException
except ImportError:
    FastAPI = None
    HTTPException = None


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

ENROLLMENT_FILE = DATA_DIR / "sample_enrollment.csv"
ATTENDANCE_FILE = DATA_DIR / "sample_attendance.csv"
PERFORMANCE_FILE = DATA_DIR / "sample_performance.csv"


ENROLLMENT_COLUMNS = [
    "student_id",
    "school_id",
    "enrollment_date",
    "grade",
    "gender",
    "category"
]

ATTENDANCE_COLUMNS = [
    "student_id",
    "school_id",
    "attendance_date",
    "attended_hours"
]

PERFORMANCE_COLUMNS = [
    "student_id",
    "school_id",
    "exam_name",
    "score",
    "max_score"
]


# ==========================================
# 1. ENROLLMENT DATA GENERATION
# ==========================================

def generate_enrollment_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if ENROLLMENT_FILE.exists():
        return

    rng = random.Random(42)

    grades = [
        "5", "6", "7", "8", "9", "10", "", "Invalid"
    ]

    with open(
        ENROLLMENT_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=ENROLLMENT_COLUMNS
        )
        writer.writeheader()

        for number in range(1, 41):
            enrollment_date = date(2026, 1, 1) + timedelta(
                days=rng.randint(0, 300)
            )

            writer.writerow({
                "student_id": f"STU{number:03d}",
                "school_id": f"SCH{rng.randint(1, 8):03d}",
                "enrollment_date": enrollment_date.isoformat(),
                "grade": rng.choice(grades),
                "gender": rng.choice(["Male", "Female"]),
                "category": rng.choice(
                    ["General", "OBC", "SC", "ST"]
                )
            })


# ==========================================
# 2. ATTENDANCE DATA GENERATION
# ==========================================

def generate_attendance_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if ATTENDANCE_FILE.exists():
        return

    rng = random.Random(42)

    hours_options = [0, 4, 4.5, 5, 5.5, 6]
    hours_weights = [5, 10, 15, 25, 25, 20]

    with open(
        ATTENDANCE_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=ATTENDANCE_COLUMNS
        )
        writer.writeheader()

        today = date.today()

        for month_offset in range(5, -1, -1):
            month_number = today.month - month_offset
            year = today.year

            while month_number <= 0:
                month_number += 12
                year -= 1

            days_in_month = calendar.monthrange(
                year, month_number
            )[1]

            for student_number in range(1, 21):
                attendance_date = date(
                    year,
                    month_number,
                    rng.randint(1, days_in_month)
                )

                attended_hours = rng.choices(
                    hours_options,
                    weights=hours_weights,
                    k=1
                )[0]

                school_number = (
                    (student_number - 1) % 5
                ) + 1

                writer.writerow({
                    "student_id": f"STU{student_number:03d}",
                    "school_id": f"SCH{school_number:03d}",
                    "attendance_date": attendance_date.isoformat(),
                    "attended_hours": attended_hours
                })


# ==========================================
# 3. PERFORMANCE DATA GENERATION
# ==========================================

def generate_performance_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if PERFORMANCE_FILE.exists():
        return

    rng = random.Random(123)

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

        writer = csv.DictWriter(
            file,
            fieldnames=PERFORMANCE_COLUMNS
        )
        writer.writeheader()

        for student_number in range(1, 21):
            school_number = (
                (student_number - 1) % 8
            ) + 1

            for exam_name, max_score in exams.items():
                percentage = rng.randint(35, 98)
                score = round(
                    max_score * percentage / 100,
                    2
                )

                writer.writerow({
                    "student_id": f"STU{student_number:03d}",
                    "school_id": f"SCH{school_number:03d}",
                    "exam_name": exam_name,
                    "score": score,
                    "max_score": max_score
                })


# ==========================================
# 4. COMMON CSV LOADER
# ==========================================

def load_csv_data(file_path, required_columns):
    if not file_path.exists():
        raise FileNotFoundError(
            f"Required data file not found: {file_path.name}"
        )

    try:
        with open(
            file_path,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise ValueError("CSV file is empty.")

            missing_columns = (
                set(required_columns) - set(reader.fieldnames)
            )

            if missing_columns:
                raise ValueError(
                    "Missing columns: "
                    + ", ".join(sorted(missing_columns))
                )

            records = list(reader)

            if not records:
                raise ValueError("CSV contains no data records.")

            for record in records:
                for column in required_columns:
                    if record.get(column) is None:
                        raise ValueError(
                            f"Missing value in column: {column}"
                        )

            return records

    except csv.Error as error:
        raise ValueError(
            f"Unable to read CSV file: {error}"
        ) from error


# ==========================================
# 5. ENROLLMENT DATA LOADER
# ==========================================

def load_enrollment_data():
    records = load_csv_data(
        ENROLLMENT_FILE,
        ENROLLMENT_COLUMNS
    )

    for record in records:
        if not record["student_id"].strip():
            raise ValueError("Student ID cannot be empty.")

        if not record["school_id"].strip():
            raise ValueError("School ID cannot be empty.")

        try:
            date.fromisoformat(record["enrollment_date"])
        except ValueError as error:
            raise ValueError(
                "Invalid enrollment date."
            ) from error

    return records


# ==========================================
# 6. ATTENDANCE DATA LOADER
# ==========================================

def load_attendance_data():
    records = load_csv_data(
        ATTENDANCE_FILE,
        ATTENDANCE_COLUMNS
    )

    for record in records:
        if not record["student_id"].strip():
            raise ValueError("Student ID cannot be empty.")

        if not record["school_id"].strip():
            raise ValueError("School ID cannot be empty.")

        try:
            date.fromisoformat(record["attendance_date"])
            hours = float(record["attended_hours"])

        except ValueError as error:
            raise ValueError(
                "Invalid attendance date or hours."
            ) from error

        if not 0 <= hours <= 8:
            raise ValueError(
                "Attended hours must be between 0 and 8."
            )

    return records


# ==========================================
# 7. PERFORMANCE DATA LOADER
# ==========================================

def load_performance_data():
    records = load_csv_data(
        PERFORMANCE_FILE,
        PERFORMANCE_COLUMNS
    )

    for record in records:
        if not record["student_id"].strip():
            raise ValueError("Student ID cannot be empty.")

        if not record["school_id"].strip():
            raise ValueError("School ID cannot be empty.")

        if not record["exam_name"].strip():
            raise ValueError("Exam name cannot be empty.")

        try:
            score = float(record["score"])
            max_score = float(record["max_score"])

        except ValueError as error:
            raise ValueError(
                "Score and maximum score must be numeric."
            ) from error

        if max_score <= 0 or not 0 <= score <= max_score:
            raise ValueError(
                "Score must be between zero and maximum score."
            )

    return records


# ==========================================
# 8. GENERATE ALL REQUIRED CSV FILES
# ==========================================

def generate_all_data():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    generate_enrollment_data()
    generate_attendance_data()
    generate_performance_data()


# Generate missing data files when the application starts.
generate_all_data()


# ==========================================
# 9. FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Shiksha Sahyog Mock API",
    description=(
        "Mock API service for the Rural Education "
        "Impact Dashboard."
    ),
    version="1.0.0"
) if FastAPI else None


if app:

    @app.get("/")
    def home():
        return {
            "message": "Shiksha Sahyog API is running",
            "endpoints": [
                "/health",
                "/enrollment",
                "/attendance",
                "/performance"
            ]
        }

    # Health check endpoint
    @app.get("/health")
    def health_check():
        return {
            "status": "healthy",
            "message": "Shiksha Sahyog API is running"
        }

    # Enrollment endpoint
    @app.get("/enrollment")
    def get_enrollment():
        try:
            records = load_enrollment_data()

            return {
                "total_records": len(records),
                "enrollment_data": records
            }

        except FileNotFoundError as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            )

        except (ValueError, OSError) as error:
            raise HTTPException(
                status_code=500,
                detail=str(error)
            )

    # Attendance endpoint
    @app.get("/attendance")
    def get_attendance():
        try:
            return load_attendance_data()

        except FileNotFoundError as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            )

        except (ValueError, OSError) as error:
            raise HTTPException(
                status_code=500,
                detail=str(error)
            )

    # Performance endpoint
    @app.get("/performance")
    def get_performance():
        try:
            records = load_performance_data()

            return {
                "total_records": len(records),
                "performance_data": records
            }

        except FileNotFoundError as error:
            raise HTTPException(
                status_code=404,
                detail=str(error)
            )

        except (ValueError, OSError) as error:
            raise HTTPException(
                status_code=500,
                detail=str(error)
            )


# ==========================================
# 10. RUN APPLICATION LOCALLY
# ==========================================

if __name__ == "__main__":
    generate_all_data()

    if app is not None:
        import uvicorn

        uvicorn.run(
            app,
            host="127.0.0.1",
            port=8000
        )

    else:
        print("FastAPI is unavailable in this workspace.")
        print("All CSV data files have been generated.")
        print(f"Data directory: {DATA_DIR}")
