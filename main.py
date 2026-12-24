
import csv
import random
import calendar
from datetime import date, timedelta
from pathlib import Path

try:
    from fastapi import FastAPI, HTTPException
except ImportError:
    FastAPI = None
    HTTPException = None


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

ENROLLMENT_FILE = DATA_DIR / "sample_enrollment.csv"
ATTENDANCE_FILE = DATA_DIR / "sample_attendance.csv"
PERFORMANCE_FILE = DATA_DIR / "sample_performance.csv"


# --------------------------------------------------
# CSV COLUMN NAMES
# --------------------------------------------------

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

# Backward compatibility with attendance tests
FIELDNAMES = ATTENDANCE_COLUMNS


# --------------------------------------------------
# CSV WRITER
# --------------------------------------------------

def write_csv(file_path, columns, records):
    """Write records to a CSV file."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with file_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns
        )

        writer.writeheader()
        writer.writerows(records)


# --------------------------------------------------
# ENROLLMENT DATA GENERATION
# --------------------------------------------------

def generate_enrollment_data():
    """Generate sample student enrollment records."""

    if ENROLLMENT_FILE.exists():
        return

    rng = random.Random(42)

    grades = ["5", "6", "7", "8", "9", "10", "", "Invalid"]
    genders = ["Male", "Female"]
    categories = ["General", "OBC", "SC", "ST"]

    records = []

    for number in range(1, 41):

        enrollment_date = (
            date(2026, 1, 1)
            + timedelta(days=rng.randint(0, 300))
        )

        records.append({
            "student_id": f"STU{number:03d}",
            "school_id": f"SCH{rng.randint(1, 8):03d}",
            "enrollment_date": enrollment_date.isoformat(),
            "grade": rng.choice(grades),
            "gender": rng.choice(genders),
            "category": rng.choice(categories)
        })

    write_csv(
        ENROLLMENT_FILE,
        ENROLLMENT_COLUMNS,
        records
    )


# --------------------------------------------------
# ATTENDANCE DATA GENERATION
# --------------------------------------------------

def generate_attendance_data():
    """Generate attendance records for the last six months."""

    if ATTENDANCE_FILE.exists():
        return

    rng = random.Random(42)

    hours_options = [0, 4, 4.5, 5, 5.5, 6]
    hours_weights = [5, 10, 15, 25, 25, 20]

    records = []
    today = date.today()

    for month_offset in range(6):

        month_number = today.month - month_offset
        year = today.year

        while month_number <= 0:
            month_number += 12
            year -= 1

        last_day = calendar.monthrange(
            year,
            month_number
        )[1]

        for student_number in range(1, 21):

            attendance_day = rng.randint(1, last_day)

            attendance_date = date(
                year,
                month_number,
                attendance_day
            )

            attended_hours = rng.choices(
                hours_options,
                weights=hours_weights,
                k=1
            )[0]

            records.append({
                "student_id": f"STU{student_number:03d}",
                "school_id": f"SCH{((student_number - 1) % 5) + 1:03d}",
                "attendance_date": attendance_date.isoformat(),
                "attended_hours": attended_hours
            })

    write_csv(
        ATTENDANCE_FILE,
        ATTENDANCE_COLUMNS,
        records
    )


# --------------------------------------------------
# PERFORMANCE DATA GENERATION
# --------------------------------------------------

def generate_performance_data():
    """Generate sample examination performance records."""

    if PERFORMANCE_FILE.exists():
        return

    rng = random.Random(123)

    exams = {
        "Unit Test": 50,
        "Midterm": 100,
        "Final": 100
    }

    records = []

    for student_number in range(1, 21):

        school_id = (
            f"SCH{((student_number - 1) % 8) + 1:03d}"
        )

        for exam_name, max_score in exams.items():

            percentage = rng.randint(35, 98)

            score = round(
                max_score * percentage / 100,
                2
            )

            records.append({
                "student_id": f"STU{student_number:03d}",
                "school_id": school_id,
                "exam_name": exam_name,
                "score": score,
                "max_score": max_score
            })

    write_csv(
        PERFORMANCE_FILE,
        PERFORMANCE_COLUMNS,
        records
    )


# --------------------------------------------------
# GENERATE ALL SAMPLE FILES
# --------------------------------------------------

def generate_all_data():
    """Create missing sample CSV files."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    generate_enrollment_data()
    generate_attendance_data()
    generate_performance_data()


# --------------------------------------------------
# COMMON CSV LOADER
# --------------------------------------------------

def load_csv_data(file_path, required_columns):
    """Load CSV records and validate required columns."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"CSV file not found: {file_path.name}"
        )

    with file_path.open(
        "r",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        reader = csv.DictReader(file)

        if reader.fieldnames is None:
            raise ValueError(
                f"{file_path.name} has no header."
            )

        missing_columns = [
            column
            for column in required_columns
            if column not in reader.fieldnames
        ]

        if missing_columns:
            raise ValueError(
                f"Missing columns in {file_path.name}: "
                f"{missing_columns}"
            )

        records = list(reader)

    if not records:
        raise ValueError(
            f"No records found in {file_path.name}."
        )

    return records


# --------------------------------------------------
# ENROLLMENT DATA LOADER
# --------------------------------------------------

def load_enrollment_data():
    """Load and validate enrollment records."""

    records = load_csv_data(
        ENROLLMENT_FILE,
        ENROLLMENT_COLUMNS
    )

    for record in records:

        if not record["student_id"].strip():
            raise ValueError(
                "Enrollment record has an empty student_id."
            )

        if not record["school_id"].strip():
            raise ValueError(
                "Enrollment record has an empty school_id."
            )

        try:
            date.fromisoformat(record["enrollment_date"])
        except (ValueError, TypeError):
            raise ValueError(
                "Enrollment date must be a valid ISO date."
            )

    return records


# --------------------------------------------------
# ATTENDANCE DATA LOADER
# --------------------------------------------------

def load_attendance_data():
    """Load and validate attendance records."""

    records = load_csv_data(
        ATTENDANCE_FILE,
        ATTENDANCE_COLUMNS
    )

    for record in records:

        if not record["student_id"].strip():
            raise ValueError(
                "Attendance record has an empty student_id."
            )

        if not record["school_id"].strip():
            raise ValueError(
                "Attendance record has an empty school_id."
            )

        try:
            date.fromisoformat(record["attendance_date"])
        except (ValueError, TypeError):
            raise ValueError(
                "Attendance date must be a valid ISO date."
            )

        try:
            hours = float(record["attended_hours"])
        except (ValueError, TypeError):
            raise ValueError(
                "Attended hours must be a valid number."
            )

        if not 0 <= hours <= 8:
            raise ValueError(
                "Attended hours must be between 0 and 8."
            )

    return records


# --------------------------------------------------
# PERFORMANCE DATA LOADER
# --------------------------------------------------

def load_performance_data():
    """Load and validate examination performance records."""

    records = load_csv_data(
        PERFORMANCE_FILE,
        PERFORMANCE_COLUMNS
    )

    for record in records:

        if not record["student_id"].strip():
            raise ValueError(
                "Performance record has an empty student_id."
            )

        if not record["school_id"].strip():
            raise ValueError(
                "Performance record has an empty school_id."
            )

        if not record["exam_name"].strip():
            raise ValueError(
                "Performance record has an empty exam_name."
            )

        try:
            score = float(record["score"])
            max_score = float(record["max_score"])
        except (ValueError, TypeError):
            raise ValueError(
                "Performance scores must be valid numbers."
            )

        if (
            not (score >= 0 and score <= max_score)
            or not (max_score > 0)
        ):
            raise ValueError(
                "Invalid performance score."
            )

    return records


# --------------------------------------------------
# API ERROR HANDLING
# --------------------------------------------------

def handle_api_error(error):
    """Convert data errors into appropriate HTTP responses."""

    if isinstance(error, FileNotFoundError):
        status_code = 404

    elif isinstance(error, ValueError):
        status_code = 422

    else:
        status_code = 500

    if HTTPException is not None:
        raise HTTPException(
            status_code=status_code,
            detail=str(error)
        ) from error

    raise error


# --------------------------------------------------
# API ENDPOINT FUNCTIONS
# --------------------------------------------------

def health_check():
    """Return the API service status."""

    return {
        "status": "healthy",
        "message": "Shiksha Sahyog API is running"
    }


def get_enrollment():
    """Return enrollment data."""

    try:
        records = load_enrollment_data()

        return {
            "total_records": len(records),
            "enrollment_data": records
        }

    except (FileNotFoundError, ValueError, OSError) as error:
        handle_api_error(error)


def get_attendance():
    """Return attendance data as a JSON list."""

    try:
        return load_attendance_data()

    except (FileNotFoundError, ValueError, OSError) as error:
        handle_api_error(error)


def get_performance():
    """Return examination performance data."""

    try:
        records = load_performance_data()

        return {
            "total_records": len(records),
            "performance_data": records
        }

    except (FileNotFoundError, ValueError, OSError) as error:
        handle_api_error(error)


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = None

if FastAPI is not None:

    app = FastAPI(
        title="Shiksha Sahyog API",
        description=(
            "Mock API service for the "
            "Rural Education Impact Dashboard"
        ),
        version="1.0.0"
    )

    @app.get("/")
    def home():
        return {
            "message": "Welcome to Shiksha Sahyog API",
            "endpoints": [
                "/health",
                "/enrollment",
                "/attendance",
                "/performance"
            ]
        }

    @app.get("/health")
    def health():
        return health_check()

    @app.get("/enrollment")
    def enrollment():
        return get_enrollment()

    @app.get("/attendance")
    def attendance():
        return get_attendance()

    @app.get("/performance")
    def performance():
        return get_performance()


# --------------------------------------------------
# APPLICATION EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    generate_all_data()

    if app is None:

        print(
            "FastAPI is not installed. "
            "Install dependencies using:"
        )
        print("pip install -r requirements.txt")

    else:

        import uvicorn

        print("Starting Shiksha Sahyog API...")
        print("API URL: http://127.0.0.1:8000")
        print("Documentation: http://127.0.0.1:8000/docs")

        uvicorn.run(
            app,
            host="0.0.0.0",
            port=8000
        )
        
