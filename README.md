# Shiksha Sahyog API – Mock Data Service

## Overview

This project provides a mock API service for the Shiksha Sahyog Foundation's Rural Education Impact Dashboard.

It provides sample data for student enrollment, attendance, and academic performance.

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

## Requirements

- Python 3.9 or later
- FastAPI
- Uvicorn

## Installation

Open a terminal inside the `shiksha_sahyog_api` directory and run:

```bash
pip install -r requirements.txt
```

## Run the API

Start the service using:

```bash
python main.py
```

The API will be available at:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API welcome message |
| GET | `/health` | Checks API status |
| GET | `/enrollment` | Returns enrollment records |
| GET | `/attendance` | Returns attendance records |
| GET | `/performance` | Returns performance records |

### Response formats

- `/enrollment`: Returns `total_records` and `enrollment_data`.
- `/attendance`: Returns a JSON list of attendance records.
- `/performance`: Returns `total_records` and `performance_data`.
- `/health`: Returns the service status and a message.

## Data Files

The service stores its generated CSV files in the `data/` directory. Missing sample files are generated automatically when the application starts.

## Run Tests

Run the automated tests using:

```bash
pytest -v
```

The tests check CSV files, data validation, response formats, and API routes when FastAPI is available.

## Error Handling

The service handles missing CSV files, missing required columns, invalid dates, and invalid attendance or performance values.

## Team

Team-epsilon  
Project: Rural Education Impact Dashboard  
Component: Shiksha Sahyog API (Mock Data Service)


## Data Analytics Pipeline

This pipeline cleans enrollment, attendance, and performance data and calculates key school metrics.

### Requirements
Install pandas:

pip install pandas

### How to Run

Run this command from the project root:

python data_analytics_pipeline/src/main.py

### Output

The pipeline generates `data/aggregated_metrics.csv` containing:
- Average attendance hours per school
- Student pass rate per school
- Total enrollment count per school
- Average final exam score where available

The pipeline also uses logging to track each processing step.
