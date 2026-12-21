# Rural Education Impact Dashboard — Enrollment & Attendance Report

**Client:** Shiksha Sahyog Foundation  
**Team:** Team-epsilon · EDA & Visualization (Reporting & Storytelling)  
**Ticket:** `DA-0002-W5-01`  
**Generated:** 2026-12-21

> **Note:** Generated from temporary synthetic sample data because Day 3 cleaned_enrollment.csv and cleaned_attendance.csv from data_analytics_pipeline/ are not yet in the repository. Re-run python src/main.py once the pipeline outputs are available.

## Executive Summary

| Metric | Value |
| --- | --- |
| Total Enrollments | 12 |
| Unique Students | 12 |
| Schools (Enrollment Data) | 4 |
| Attendance Period | 2023-01 to 2023-03 |
| Overall Avg. Monthly Attendance Rate | 68.58% |
| Overall Avg. Attended Hours / Record | 5.49 hrs |

---

## 1. Student Enrollment Analysis

- **Total Enrollments:** 12
- **Unique Students:** 12

### Enrollment by Grade

| Grade | Student Count | Share (%) |
| --- | --- | --- |
| 5 | 3 | 25.00% |
| 6 | 2 | 16.67% |
| 7 | 2 | 16.67% |
| 8 | 2 | 16.67% |
| 9 | 2 | 16.67% |
| 10 | 1 | 8.33% |

### Enrollment by Gender

| Gender | Student Count | Share (%) |
| --- | --- | --- |
| Female | 7 | 58.33% |
| Male | 5 | 41.67% |

### Enrollment by Category

| Category | Student Count | Share (%) |
| --- | --- | --- |
| General | 4 | 33.33% |
| OBC | 3 | 25.00% |
| SC | 3 | 25.00% |
| ST | 2 | 16.67% |

### Visualization: Enrollment Breakdown

![Student Enrollment Breakdown](charts/enrollment_breakdown.png)

---

## 2. Monthly Attendance Analysis

> **Methodology:** `cleaned_attendance.csv` provides `attended_hours` without an expected-hours column. Monthly attendance rate is computed assuming **8 expected hours/day**, capped to `[0%, 100%]`: `clip(attended_hours / 8, 0, 1) * 100`.

### Average Monthly Attendance Rate per School

| School ID | Month | Avg. Attended Hours | Avg. Attendance Rate (%) | Records |
| --- | --- | --- | --- | --- |
| SCH01 | 2023-01 | 7.00 | 87.50% | 3 |
| SCH01 | 2023-02 | 7.33 | 91.67% | 3 |
| SCH01 | 2023-03 | 6.50 | 81.25% | 2 |
| SCH02 | 2023-01 | 4.67 | 58.33% | 3 |
| SCH02 | 2023-02 | 4.33 | 54.17% | 3 |
| SCH02 | 2023-03 | 5.50 | 68.75% | 2 |
| SCH03 | 2023-01 | 3.67 | 45.83% | 3 |
| SCH03 | 2023-02 | 3.33 | 41.67% | 3 |
| SCH03 | 2023-03 | 4.50 | 56.25% | 2 |
| SCH04 | 2023-01 | 6.33 | 79.17% | 3 |
| SCH04 | 2023-02 | 5.67 | 70.83% | 3 |
| SCH04 | 2023-03 | 7.00 | 87.50% | 2 |

### School-Level Average Attendance Summary

| School ID | Avg. Monthly Attendance Rate (%) | Avg. Attended Hours | Months Observed | Total Records |
| --- | --- | --- | --- | --- |
| SCH03 | 47.92% | 3.83 | 3 | 8 |
| SCH02 | 60.42% | 4.83 | 3 | 8 |
| SCH04 | 79.17% | 6.33 | 3 | 8 |
| SCH01 | 86.81% | 6.94 | 3 | 8 |

### Visualization: Monthly Attendance Trend

![Monthly Attendance Rate Trend](charts/attendance_trend.png)

### Visualization: Attendance Rate Heatmap

![Attendance Rate Heatmap](charts/attendance_heatmap.png)

---

## 3. Low-Attendance Schools (Top 3 Lowest)

| School ID | Avg. Monthly Attendance Rate (%) | Avg. Attended Hours | Months Observed | Total Records |
| --- | --- | --- | --- | --- |
| SCH03 | 47.92% | 3.83 | 3 | 8 |
| SCH02 | 60.42% | 4.83 | 3 | 8 |
| SCH04 | 79.17% | 6.33 | 3 | 8 |

---

## 4. Key Takeaways

- **Largest grade cohort:** Grade 5 with 3 student(s) (25.00%).
- **Gender split leader:** Female accounts for 7 enrollment(s) (58.33%).
- **Largest category group:** General with 4 enrollment(s) (33.33%).
- **Attendance gap:** `SCH03` recorded the lowest average monthly attendance (47.92%), compared to `SCH01` at 86.81%.
- **Recommended follow-up:** Prioritize attendance outreach and root-cause review for `SCH03`, `SCH02`, `SCH04`.
