# Shiksha Sahyog API – Mock Data Service

## About the Project

This project is part of the Rural Education Impact Dashboard developed for Shiksha Sahyog Foundation.

My task was to bring the enrollment, attendance and performance APIs together into one application so that the dashboard team can access all the required student data from a single service.

## What I Implemented

- Combined all three API endpoints into one FastAPI application.
- Added `/enrollment` to provide student enrollment records.
- Added `/attendance` to provide student attendance records.
- Added `/performance` to provide student exam results.
- Added `/health` to check whether the API is running.
- Added checks for missing files, incorrect CSV columns and invalid data.
- Kept all generated CSV files inside the `data/` directory.
- Added automated tests to check the data and endpoint responses.

## Project Structure

```text
shiksha_sahyog_api/
├── main.py
├── README.md
├── requirements.txt
├── test_main.py
└── data/
    ├── sample_enrollment.csv
    ├── sample_attendance.csv
    └── sample_performance.csv
```

## How to Run Locally

First, install the required packages:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
python main.py
```

The API will run at:

`http://127.0.0.1:8000`

## Available Endpoints

| Endpoint | Purpose |
|---|---|
| `/` | API information |
| `/health` | Check API status |
| `/enrollment` | Get enrollment data |
| `/attendance` | Get attendance data |
| `/performance` | Get performance data |

You can also open the API documentation at:

`http://127.0.0.1:8000/docs`

## Run Tests

Run the automated tests using:

```bash
pytest -v
```

## Error Handling

The application checks whether the required CSV files exist and whether their columns and data are valid. Missing files return a 404 response, while invalid data or file-reading errors return a 500 response.

## Note

The tests can be run in the browser workspace, but FastAPI and Uvicorn need to be installed and run locally to verify the live API endpoints.

**Team:** Team-epsilon

**Project:** Rural Education Impact Dashboard

**Part:** Shiksha Sahyog API (Mock Data Service)