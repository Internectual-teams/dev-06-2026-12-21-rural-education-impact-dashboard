
# SD-063-W3-01 - Generate Sample Enrollment Data

## Project Overview

Shiksha Sahyog Foundation works to improve educational outcomes in rural areas of India. This project provides a mock student enrollment data service to help the data analytics team process and analyze student information.

The application generates sample enrollment records, stores them in a CSV file, and provides the data through a FastAPI endpoint.

## Features

- Generates 40 sample student enrollment records.
- Includes six required data fields.
- Supports multiple grades, genders, schools, and categories.
- Includes missing and invalid grade values to simulate real-world data issues.
- Saves generated records in a CSV file.
- Provides a REST API to access enrollment data in JSON format.
- Automatically creates the data directory when needed.
- Handles missing files and invalid CSV headers.

## Project Structure

```text
project/
│
├── main.py
├── README.md
└── data/
    └── sample_enrollment.csv
```

## CSV Fields

| Field | Description |
|---|---|
| student_id | Unique student identifier |
| school_id | School identifier |
| enrollment_date | Student enrollment date |
| grade | Student grade |
| gender | Student gender |
| category | Student social category |

## Sample Data

The generated CSV contains 40 records with different schools, enrollment dates, grades, genders, and categories.

Six records contain missing or invalid grade values to help test data cleaning and validation.

## Requirements

- Python 3.9 or later
- FastAPI
- Uvicorn

## Installation

Install the required packages:

```bash
pip install fastapi uvicorn
```

## How to Run

Run the application:

```bash
python main.py
```

The application generates the CSV file automatically and starts the FastAPI server.

## API Endpoint

### GET /enrollment

Returns all student enrollment records in JSON format.

Example:

```text
http://127.0.0.1:8000/enrollment
```

### API Documentation

FastAPI automatically provides interactive API documentation at:

```text
http://127.0.0.1:8000/docs
```

## Implementation Approach

The application uses Python's built-in CSV module to generate and store enrollment records.

The random module creates variations in student information, while the datetime module generates enrollment dates.

FastAPI provides the GET endpoint, which reads the CSV file and returns the records as JSON.

The application also checks whether the CSV file exists and validates its column headers before returning the data.

## Testing

The following checks should be performed:

1. Confirm that the CSV file is generated successfully.
2. Verify that the CSV contains at least 30 records.
3. Check that all six required columns are present.
4. Confirm that at least five records have missing or invalid grades.
5. Start the FastAPI application.
6. Open `/enrollment` and verify the JSON response.
7. Open `/docs` to test the API interactively.

## Team

- Team: Team-epsilon
- Organization: Shiksha Sahyog Foundation
- Sprint: Sprint 3
- Ticket: SD-063-W3-01
- Component: Shiksha Sahyog API (Mock Data Service)
