
import csv
import pytest
import main
from datetime import date


# ==========================================
# CSV FILE GENERATION TESTS
# ==========================================

def test_all_csv_files_exist():
    assert main.ENROLLMENT_FILE.exists()
    assert main.ATTENDANCE_FILE.exists()
    assert main.PERFORMANCE_FILE.exists()


def test_enrollment_data():
    records = main.load_enrollment_data()

    assert len(records) >= 40
    assert set(main.ENROLLMENT_COLUMNS).issubset(records[0].keys())


def test_attendance_data():
    records = main.load_attendance_data()

    assert len(records) >= 50
    assert set(main.ATTENDANCE_COLUMNS).issubset(records[0].keys())


def test_performance_data():
    records = main.load_performance_data()

    assert len(records) >= 40
    assert set(main.PERFORMANCE_COLUMNS).issubset(records[0].keys())


# ==========================================
# ATTENDANCE VALIDATION TESTS
# ==========================================

def test_attendance_hours_are_valid():
    records = main.load_attendance_data()

    for record in records:
        hours = float(record["attended_hours"])
        assert 0 <= hours <= 8


def test_attendance_dates_are_valid():
    records = main.load_attendance_data()

    for record in records:
        date.fromisoformat(record["attendance_date"])


# ==========================================
# PERFORMANCE VALIDATION TESTS
# ==========================================

def test_multiple_exams_per_student():
    records = main.load_performance_data()
    student_exams = {}

    for record in records:
        student_id = record["student_id"]

        student_exams.setdefault(
            student_id, set()
        ).add(record["exam_name"])

    assert all(
        len(exams) >= 2
        for exams in student_exams.values()
    )


def test_performance_scores_are_valid():
    records = main.load_performance_data()

    for record in records:
        score = float(record["score"])
        maximum = float(record["max_score"])

        assert maximum > 0
        assert 0 <= score <= maximum


# ==========================================
# ERROR HANDLING TESTS
# ==========================================

def test_missing_attendance_file(monkeypatch, tmp_path):
    missing_file = tmp_path / "missing_attendance.csv"

    monkeypatch.setattr(
        main,
        "ATTENDANCE_FILE",
        missing_file
    )

    with pytest.raises(FileNotFoundError):
        main.load_attendance_data()


def test_invalid_performance_score(monkeypatch, tmp_path):
    invalid_file = tmp_path / "invalid_performance.csv"

    with open(
        invalid_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=main.PERFORMANCE_COLUMNS
        )

        writer.writeheader()

        writer.writerow({
            "student_id": "STU001",
            "school_id": "SCH001",
            "exam_name": "Midterm",
            "score": 110,
            "max_score": 100
        })

    monkeypatch.setattr(
        main,
        "PERFORMANCE_FILE",
        invalid_file
    )

    with pytest.raises(ValueError):
        main.load_performance_data()


# ==========================================
# API ENDPOINT TESTS
# ==========================================

@pytest.mark.skipif(
    main.app is None,
    reason="FastAPI unavailable in browser workspace"
)
def test_enrollment_endpoint_response():
    response = main.get_enrollment()

    assert "total_records" in response
    assert "enrollment_data" in response
    assert response["total_records"] >= 40


@pytest.mark.skipif(
    main.app is None,
    reason="FastAPI unavailable in browser workspace"
)
def test_attendance_endpoint_response():
    response = main.get_attendance()

    assert isinstance(response, list)
    assert len(response) >= 50


@pytest.mark.skipif(
    main.app is None,
    reason="FastAPI unavailable in browser workspace"
)
def test_performance_endpoint_response():
    response = main.get_performance()

    assert "total_records" in response
    assert "performance_data" in response
    assert response["total_records"] >= 40


@pytest.mark.skipif(
    main.app is None,
    reason="FastAPI unavailable in browser workspace"
)
def test_health_endpoint():
    response = main.health_check()

    assert response["status"] == "healthy"
    assert "message" in response
