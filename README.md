
# SD-063-W3-02 - Generate Sample Attendance Data

## Project Overview

This project generates mock student attendance data for the Shiksha Sahyog Foundation's Rural Education Impact Dashboard.

The data can be used by the analytics team to study student attendance patterns across different schools and dates.

## Features

- Generates 140 sample attendance records.
- Includes 20 students across 5 schools.
- Generates attendance dates covering the previous six months.
- Includes multiple months for time-series analysis.
- Represents absences using zero attended hours.
- Saves records in CSV format.
- Provides a FastAPI GET endpoint at `/attendance`.
- Validates attendance records while reading CSV data.
- Includes automated unit tests.

## Project Structure

```text
project/
├── main.py
├── README.md
├── data/
│   └── sample_attendance.csv
└── tests/
    └── test_attendance.py
```

## CSV Fields

| Field | Description |
|---|---|
| student_id | Unique student identifier |
| school_id | School identifier |
| attendance_date | Date of attendance |
| attended_hours | Number of hours attended |

## How It Works

1. Python generates attendance dates covering the previous 183 days.
2. It creates records for 20 students assigned to 5 schools.
3. Attendance hours are generated using predefined realistic values.
4. The records are saved in `data/sample_attendance.csv`.
5. The FastAPI endpoint reads the CSV and returns the records in JSON format.

## How to Run

Generate the attendance CSV:

```bash
python main.py
```

Install API dependencies:

```bash
pip install fastapi uvicorn
```

Start the API:

```bash
uvicorn main:app --reload
```

## API Endpoint

**GET** `/attendance`

Example response:

```json
[
  {
    "student_id": "STU001",
    "school_id": "SCH001",
    "attendance_date": "2026-07-15",
    "attended_hours": 5.5
  }
]
```

Open the interactive API documentation at:

`http://127.0.0.1:8000/docs`

## Running Tests

Run the automated tests:

```bash
python -m unittest discover -s tests -v
```

## Error Handling

- Returns HTTP 404 if the attendance CSV file is missing.
- Returns HTTP 500 if the CSV contains invalid attendance data or cannot be read.
- Validates required columns, dates, IDs and attendance hours.

## Technologies Used

- Python
- CSV module
- FastAPI
- Uvicorn
- Unittest

## Notes

The dataset contains mock information generated for development and testing purposes. It does not contain actual student records.
