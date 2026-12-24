# SD-063-W3-03 – Student Performance Data

## About the Project

This task is part of the Shiksha Sahyog Foundation project. My work was to create sample student performance data that can be used by the analytics team to understand students' academic progress.

## What I Did

- Created a Python script to generate student performance data.
- Saved the generated data in `data/sample_performance.csv`.
- Added different exams like Unit Test, Midterm and Final for each student.
- Generated scores based on the maximum marks of each exam.
- Added a GET `/performance` endpoint to read the CSV data and return it in JSON format.
- Added tests to check the CSV file, records, columns and scores.

## Files

- `main.py` – Generates the data and contains the API endpoints.
- `test_main.py` – Contains tests for the performance data.
- `data/sample_performance.csv` – Stores the generated student records.

## How to Run

Generate the data:

```bash
python main.py
```

Install the required packages:

```bash
pip install fastapi uvicorn pytest
```

Start the API:

```bash
uvicorn main:app --reload
```

Open the performance endpoint:

```text
http://127.0.0.1:8000/performance
```

Run the tests:

```bash
pytest -v
```

## Testing

I ran the tests using pytest, and all 7 tests passed.

FastAPI could not run in the browser workspace, so the API endpoint still needs to be checked locally.

**Team:** Team-epsilon  
**Project:** Rural Education Impact Dashboard