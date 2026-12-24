
from datetime import date

import pytest
import main


# Generate missing CSV files before running tests.
main.generate_all_data()


def test_all_csv_files_exist():
    assert main.ENROLLMENT_FILE.exists()
    assert main.ATTENDANCE_FILE.exists()
    assert main.PERFORMANCE_FILE.exists()


def test_enrollment_data():
    records = main.load_enrollment_data()

    assert len(records) >= 30
    assert all(
        column in records[0]
        for column in main.ENROLLMENT_COLUMNS
    )


def test_attendance_data():
    records = main.load_attendance_data()

    assert len(records) >= 50
    assert all(
        column in records[0]
        for column in main.ATTENDANCE_COLUMNS
    )


def test_performance_data():
    records = main.load_performance_data()

    assert len(records) >= 30
    assert all(
        column in records[0]
        for column in main.PERFORMANCE_COLUMNS
    )


def test_attendance_hours_are_valid():
    records = main.load_attendance_data()

    for record in records:
        hours = float(record["attended_hours"])
        assert 0 <= hours <= 8


def test_attendance_dates_are_valid():
    records = main.load_attendance_data()

    for record in records:
        date.fromisoformat(record["attendance_date"])


def test_multiple_exams_per_student():
    records = main.load_performance_data()
    exams_by_student = {}

    for record in records:
        student_id = record["student_id"]

        if student_id not in exams_by_student:
            exams_by_student[student_id] = set()

        exams_by_student[student_id].add(record["exam_name"])

    for exams in exams_by_student.values():
        assert len(exams) >= 2


def test_performance_scores_are_valid():
    records = main.load_performance_data()

    for record in records:
        score = float(record["score"])
        maximum = float(record["max_score"])

        assert maximum > 0
        assert 0 <= score <= maximum


def test_enrollment_response_format():
    response = main.get_enrollment()

    assert isinstance(response, dict)
    assert "total_records" in response
    assert "enrollment_data" in response
    assert response["total_records"] == len(
        response["enrollment_data"]
    )


def test_attendance_response_format():
    response = main.get_attendance()

    assert isinstance(response, list)
    assert len(response) > 0


def test_performance_response_format():
    response = main.get_performance()

    assert isinstance(response, dict)
    assert "total_records" in response
    assert "performance_data" in response
    assert response["total_records"] == len(
        response["performance_data"]
    )


def test_health_response():
    response = main.health_check()

    assert response["status"] == "healthy"
    assert "message" in response


@pytest.mark.skipif(
    main.app is None,
    reason="FastAPI is unavailable in this workspace"
)
def test_fastapi_routes():
    from fastapi.testclient import TestClient

    client = TestClient(main.app)

    assert client.get("/health").status_code == 200
    assert client.get("/enrollment").status_code == 200
    assert client.get("/attendance").status_code == 200
    assert client.get("/performance").status_code == 200
