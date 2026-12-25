# Rural Education Impact Dashboard

**Team-epsilon** · Internectual Project Team · Sprint 2026-12-21 to 2026-12-25

## Client: Shiksha Sahyog Foundation

Shiksha Sahyog Foundation works to improve educational outcomes in underserved rural areas of India. They currently struggle to aggregate and visualize data from various programs, making it difficult to assess impact, report to donors, and make data-driven decisions. They need a centralized dashboard to consolidate program data and present key metrics effectively.

**Sprint goal:** Develop a dashboard to visualize the impact of rural education programs, enabling stakeholders to track key performance indicators and identify areas for improvement.

## Team and parts

- **kaushik nitin lanjewar**: Shiksha Sahyog API (Mock Data Service)

- **Praveenya RV**: Data Analytics Pipeline (Data Cleaning & Aggregation) (integration owner this week)

- **Vignesh Aadepu**: EDA & Visualization (Reporting & Storytelling)

## Contract between the parts

## Project Structure
```
/
|-- README.md
|-- shiksha_sahyog_api/
|   |-- main.py
|   |-- requirements.txt
|   |-- data/
|   |   |-- sample_enrollment.csv
|   |   |-- sample_attendance.csv
|   |   |-- sample_performance.csv
|-- data_analytics_pipeline/
|   |-- src/
|   |   |-- __init__.py
|   |   |-- cleaning.py
|   |   |-- aggregation.py
|   |   |-- reporting.py
|   |-- requirements.txt
|   |-- data/
|   |   |-- cleaned_enrollment.csv
|   |   |-- cleaned_attendance.csv
|   |   |-- aggregated_metrics.csv
|-- eda_visualization/
|   |-- src/
|   |   |-- __init__.py
|   |   |-- explore.py
|   |   |-- visualize.py
|   |   |-- main.py
|   |-- tests/
|   |   |-- test_eda.py
|   |-- requirements.txt
|   |-- data/
|   |   |-- charts/
|   |   |-- final_report.md
```

## Interfaces

**1. Shiksha Sahyog API (Backend)**
- Provides mock data endpoints for enrollment, attendance, and performance.
- Base URL: `http://localhost:8000` (configurable, mock for local execution)

*   `GET /enrollment`: Returns mock enrollment data.
    *   Response (JSON):
        ```json
        [
          {"student_id": "S001", "school_id": "SCH01", "enrollment_date": "2023-01-15", "grade": "5", "gender": "Male", "category": "General"},
          ...
        ]
        ```
*   `GET /attendance`: Returns mock attendance data.
    *   Response (JSON):
        ```json
        [
          {"student_id": "S001", "school_id": "SCH01", "attendance_date": "2023-03-10", "attended_hours": 6},
          ...
        ]
        ```
*   `GET /performance`: Returns mock student performance data.
    *   Response (JSON):
        ```json
        [
          {"student_id": "S001", "school_id": "SCH01", "exam_name": "Midterm", "score": 85, "max_score": 100},
          ...
        ]
        ```

**2. Data Analytics Pipeline (Data Processing)**
- Reads raw CSV data, cleans it, performs aggregations, and saves processed CSV files.
- Functions:
    *   `cleaning.clean_enrollment(raw_data_path)`: Cleans enrollment CSV.
    *   `cleaning.clean_attendance(raw_data_path)`: Cleans attendance CSV.
    *   `cleaning.clean_performance(raw_data_path)`: Cleans performance CSV.
    *   `aggregation.aggregate_metrics(cleaned_enrollment_path, cleaned_attendance_path, cleaned_performance_path)`: Computes key metrics.
    *   `reporting.save_aggregated_metrics(aggregated_data, output_path)`: Saves aggregated data to CSV.

**3. EDA & Visualization (Frontend Reporting)**
- Consumes aggregated data and generates reports and visualizations.
- Functions:
    *   `visualize.create_enrollment_report(data)`: Generates enrollment statistics.
    *   `visualize.create_attendance_heatmap(data)`: Generates attendance heatmap.
    *   `visualize.create_performance_distribution(data)`: Generates performance score distribution chart.
    *   `visualize.generate_insight_report(charts, metrics)`: Compiles charts and metrics into a final report.

## Shared Files

| File Name                | Produced By             | Used By                 | Ready By Day | Sample Content (First Consumer)                                                                                                                               |
| :----------------------- | :---------------------- | :---------------------- | :----------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| sample_enrollment.csv    | Shiksha Sahyog API      | Data Analytics Pipeline | 1            | `student_id,school_id,enrollment_date,grade,gender,category\nS001,SCH01,2023-01-15,5,Male,General\nS002,SCH01,2023-01-16,5,Female,SC`                   |
| sample_attendance.csv    | Shiksha Sahyog API      | Data Analytics Pipeline | 1            | `student_id,school_id,attendance_date,attended_hours\nS001,SCH01,2023-03-10,6\nS002,SCH01,2023-03-10,7`                                                           |
| sample_performance.csv   | Shiksha Sahyog API      | Data Analytics Pipeline | 1            | `student_id,school_id,exam_name,score,max_score\nS001,SCH01,Midterm,85,100\nS002,SCH01,Midterm,78,100`                                                              |
| cleaned_enrollment.csv   | Data Analytics Pipeline | EDA & Visualization     | 3            | `student_id,school_id,enrollment_date,grade,gender,category\nS001,SCH01,2023-01-15,5,Male,General\nS002,SCH01,2023-01-16,5,Female,SC`                   |
| cleaned_attendance.csv   | Data Analytics Pipeline | EDA & Visualization     | 3            | `student_id,school_id,attendance_date,attended_hours\nS001,SCH01,2023-03-10,6\nS002,SCH01,2023-03-10,7`                                                           |
| cleaned_performance.csv  | Data Analytics Pipeline | EDA & Visualization     | 3            | `student_id,school_id,exam_name,score,max_score\nS001,SCH01,Midterm,85,100\nS002,SCH01,Midterm,78,100`                                                              |
| aggregated_metrics.csv   | Data Analytics Pipeline | EDA & Visualization     | 4            | `school_id,avg_attendance_hours,pass_rate,enrollment_count\nSCH01,6.5,0.85,150\nSCH02,5.8,0.72,120`                                                              |

## Running the Product
1.  **Run the Mock API:** Navigate to `shiksha_sahyog_api/` and run `python main.py`. This will start a mock server providing sample data.
2.  **Run Data Analytics Pipeline:** Navigate to `data_analytics_pipeline/` and run `python src/main.py` (or equivalent script to trigger cleaning and aggregation). This will process raw data (using sample files) and generate `aggregated_metrics.csv`.
3.  **Run EDA & Visualization (Final Report Generation):**
    ```bash
    cd eda_visualization
    pip install -r requirements.txt
    python src/main.py
    ```
    By default, `src/main.py` auto-detects available pipeline outputs under `data_analytics_pipeline/data/` and generates all charts under `eda_visualization/data/charts/` along with the consolidated deliverable `eda_visualization/data/final_report.md`:
    - **Full report (all 4 CSVs available):** `python src/main.py --mode consolidate`
    - **Aggregated metrics only (`aggregated_metrics.csv`):** `python src/main.py --mode aggregated`
    - **Enrollment & attendance only:** `python src/main.py --mode enrollment-attendance`
    - **Performance & aggregated metrics only:** `python src/main.py --mode performance`

    Optional flags for custom file paths and thresholds:
    ```bash
    python src/main.py \
      --enrollment <path/to/cleaned_enrollment.csv> \
      --attendance <path/to/cleaned_attendance.csv> \
      --performance <path/to/cleaned_performance.csv> \
      --aggregated-metrics <path/to/aggregated_metrics.csv> \
      --expected-hours 8.0 \
      --pass-threshold 40.0
    ```
    If `aggregated_metrics.csv` includes an optional `school_category`, `category`, or `school_type` column, the script automatically adds a **School Category Performance Comparison** table and chart.

    To run the automated test suite:
    ```bash
    python -m unittest discover -s eda_visualization/tests -v
    ```
4.  **View Results:** Open `eda_visualization/data/final_report.md` to view the generated insights, strategic recommendations, and embedded visualizations.

## How we work

1. Create a branch named after your ticket key (for example `aiml-07-w5-02`). Never push directly to `main`.

2. Build your ticket in your part's folder. Commit often with clear messages.

3. Open a pull request into `main` and submit the PR link on your ticket in the Internectual workspace.

4. Review one teammate's pull request every week (comment and approve).

5. The integration owner merges approved pull requests, makes everything run together, updates this README with run steps and the live demo link.



_This repository is private during the sprint and becomes public afterwards so you can show it in your portfolio._