
from main import (
    generate_performance_data,
    load_performance_data,
    PERFORMANCE_FILE
)


def setup_module():
    generate_performance_data()


def test_csv_file_exists():
    assert PERFORMANCE_FILE.exists()


def test_minimum_40_records():
    records = load_performance_data()
    assert len(records) >= 40


def test_required_columns():
    records = load_performance_data()

    required_columns = {
        "student_id",
        "school_id",
        "exam_name",
        "score",
        "max_score"
    }

    assert required_columns.issubset(records[0].keys())


def test_multiple_exam_types():
    records = load_performance_data()

    exam_names = {
        record["exam_name"] for record in records
    }

    assert len(exam_names) >= 2


def test_multiple_exams_per_student():
    records = load_performance_data()
    student_exams = {}

    for record in records:
        student_id = record["student_id"]

        if student_id not in student_exams:
            student_exams[student_id] = set()

        student_exams[student_id].add(record["exam_name"])

    assert all(
        len(exams) >= 2
        for exams in student_exams.values()
    )


def test_scores_are_valid():
    records = load_performance_data()

    for record in records:
        score = float(record["score"])
        max_score = float(record["max_score"])

        assert max_score > 0
        assert 0 <= score <= max_score


def test_student_and_school_ids():
    records = load_performance_data()

    for record in records:
        assert record["student_id"].startswith("STU")
        assert record["school_id"].startswith("SCH")
