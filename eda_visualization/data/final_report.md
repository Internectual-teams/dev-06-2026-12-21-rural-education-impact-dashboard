# Rural Education Impact Dashboard — Final Insight Report

**Client:** Shiksha Sahyog Foundation  
**Team:** Team-epsilon · EDA & Visualization (Reporting & Storytelling)  
**Tickets Consolidated:** `DA-0002-W5-01`, `DA-0002-W5-02`, `DA-0002-W5-03`, `DA-0002-W5-04`  
**Generated:** 2026-12-25

> **Note:** Generated from temporary synthetic sample data because upstream CSVs from data_analytics_pipeline/ are not yet in the repository. Re-run python src/main.py once pipeline outputs are available.

## Introduction

This report consolidates student **enrollment**, **monthly attendance**, and **academic performance** analyses for **Shiksha Sahyog Foundation**'s rural education programs. It combines outputs from the EDA & Visualization sprint tickets into a single stakeholder-ready deliverable so program leads and donors can track reach, engagement, learning outcomes, and priority areas for improvement.

### Contents

- [Executive Summary & Key Aggregated Metrics](#executive-summary--key-aggregated-metrics)
- [School Category Performance Comparison](#school-category-performance-comparison)
- [1. Student Enrollment Analysis](#1-student-enrollment-analysis)
- [2. Monthly Attendance Analysis](#2-monthly-attendance-analysis)
- [3. Low-Attendance Schools](#3-low-attendance-schools-top-3-lowest)
- [4. Key Takeaways](#4-key-takeaways)
- [5. Student Performance Analysis](#5-student-performance-analysis-da-0002-w5-02)
- [6. Summary & Strategic Recommendations](#6-summary--strategic-recommendations)
- [Visualizations Index](#visualizations-index)

---

## Executive Summary & Key Aggregated Metrics

| Metric | Value |
| --- | --- |
| Total Enrollments (Cleaned Data) | 12 |
| Unique Students | 12 |
| Schools Covered (Enrollment) | 4 |
| Attendance Period | 2023-01 to 2023-03 |
| Overall Avg. Monthly Attendance Rate | 68.58% |
| Overall Avg. Attended Hours / Record | 5.49 hrs |
| Average Exam Score | 58.97% |
| Overall Pass Rate (Unique Students) | 83.33% |
| Overall Pass Rate (Exam Records) | 79.31% |
| Total Enrollment (`aggregated_metrics.csv`) | 515 |
| Mean School Attendance Hours (`aggregated_metrics.csv`) | 5.48 hrs |
| Mean Reported Pass Rate (`aggregated_metrics.csv`) | 70.75% |
| Attendance–Score Correlation (`r`) | `1.00` |

### Key School KPIs (`aggregated_metrics.csv`)

| School ID | Avg. Attendance Hours | Reported Pass Rate (%) | Enrollment Count |
| --- | --- | --- | --- |
| SCH01 | 6.94 | 92.00% | 150 |
| SCH02 | 4.83 | 65.00% | 120 |
| SCH03 | 3.83 | 42.00% | 110 |
| SCH04 | 6.33 | 84.00% | 135 |

### Visualization: Aggregated School Metrics Overview

![Aggregated School Metrics Overview](charts/aggregated_metrics_overview.png)

### School Category Performance Comparison

_No optional school-category column (`school_category`, `category`, or `school_type`) was found in the current `aggregated_metrics.csv`. When that column is added, this section automatically displays category-level pass-rate and attendance comparisons._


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

<!-- PERFORMANCE_ANALYSIS_START -->
---

## 5. Student Performance Analysis (`DA-0002-W5-02`)

**Ticket:** `DA-0002-W5-02` · **Updated:** 2026-12-25

> **Note:** Generated from temporary synthetic sample data because upstream CSVs from data_analytics_pipeline/ are not yet in the repository. Re-run python src/main.py once pipeline outputs are available.

> **Methodology:** Normalized score is `(score / max_score) * 100`. Pass rate uses a configurable threshold of **40%** because `cleaned_performance.csv` does not include an explicit pass/fail column.

### Performance Summary & Pass Rate

| Metric | Value |
| --- | --- |
| Valid Exam Records | 29 |
| Unique Students Assessed | 12 |
| Exams / Subjects Covered | 4 |
| Schools Covered | 4 |
| Average Exam Score | 58.97% |
| Median Exam Score | 61.00% |
| Score Std. Deviation | 17.68% |
| Overall Pass Rate (Exam Records) | 79.31% (23/29) |
| Overall Pass Rate (Unique Students) | 83.33% (10/12) |

### Performance by Exam / Subject

| Exam / Subject | Avg. Score (%) | Avg. Raw Score | Avg. Max Score | Pass Rate (%) | Records |
| --- | --- | --- | --- | --- | --- |
| English | 49.62% | 49.62 | 100.00 | 62.50% | 8 |
| Social Studies | 52.33% | 52.33 | 100.00 | 66.67% | 3 |
| Science | 63.22% | 58.78 | 94.44 | 88.89% | 9 |
| Mathematics | 65.22% | 65.22 | 100.00 | 88.89% | 9 |

### Lowest-Scoring Exams / Subjects (Bottom 3)

| Exam / Subject | Avg. Score (%) | Pass Rate (%) | Records |
| --- | --- | --- | --- |
| English | 49.62% | 62.50% | 8 |
| Social Studies | 52.33% | 66.67% | 3 |
| Science | 63.22% | 88.89% | 9 |

### Average Performance by School

| School ID | Avg. Score (%) | Pass Rate (%) | Students | Records |
| --- | --- | --- | --- | --- |
| SCH01 | 78.75% | 100.00% | 3 | 8 |
| SCH04 | 66.86% | 100.00% | 3 | 7 |
| SCH02 | 50.43% | 85.71% | 3 | 7 |
| SCH03 | 37.00% | 28.57% | 3 | 7 |

### Aggregated Metrics Overview (`aggregated_metrics.csv`)

| School ID | Avg. Attendance Hours | Reported Pass Rate (%) | Enrollment Count |
| --- | --- | --- | --- |
| SCH01 | 6.94 | 92.00% | 150 |
| SCH02 | 4.83 | 65.00% | 120 |
| SCH03 | 3.83 | 42.00% | 110 |
| SCH04 | 6.33 | 84.00% | 135 |

### Visualization: Exam Score Distribution

![Distribution of Student Exam Scores](charts/performance_distribution.png)

### Visualization: School Performance Comparison

![Average Exam Performance by School](charts/school_performance_comparison.png)

### Extension: Attendance Hours vs. Exam Score Correlation

| School ID | Avg. Attendance Hours | Avg. Exam Score (%) | Reported Pass Rate (%) | Enrollment Count |
| --- | --- | --- | --- | --- |
| SCH01 | 6.94 | 78.75% | 92.00% | 150 |
| SCH02 | 4.83 | 50.43% | 65.00% | 120 |
| SCH03 | 3.83 | 37.00% | 42.00% | 110 |
| SCH04 | 6.33 | 66.86% | 84.00% | 135 |

- **Pearson correlation (`r`):** `1.00` between school attendance hours and average exam score.

![Attendance Hours vs. Average Exam Score](charts/attendance_vs_performance.png)

### Performance Key Takeaways

- **Overall pass rate:** 83.33% of assessed students (10/12) and 79.31% of exam records met the 40% pass threshold.
- **Lowest-scoring exam/subject:** `English` averaged 49.62% (pass rate: 62.50%), making it the top priority for targeted academic support.
- **School performance spread:** `SCH01` led at 78.75% while `SCH03` trailed at 37.00%.
- **Attendance–score relationship:** School attendance hours show a **positive** correlation with average exam scores (`r = 1.00`).

<!-- PERFORMANCE_ANALYSIS_END -->

---

## 6. Summary & Strategic Recommendations

Bringing enrollment, attendance, and assessment data together shows clear school-level and subject-level opportunities to improve rural student outcomes:

- **1. Launch targeted attendance recovery programs:** Prioritize community outreach, parent check-ins, and transport/schedule barrier audits at the lowest-attendance schools (`SCH03` (47.9%), `SCH02` (60.4%), `SCH04` (79.2%)).
- **2. Strengthen academic remediation for weak subjects:** Introduce focused tutoring, learning aids, and teacher coaching for **`English`** (lowest average at 49.62%, pass rate: 62.50%), with extra focus on `SCH03` (37.00% avg. score).
- **3. Replicate high-performing school practices & track KPIs jointly:** Because attendance hours show a **positive** relationship with exam scores (`r = 1.00`), document and scale engagement practices from `SCH01` (78.75% avg. score) while tracking `aggregated_metrics.csv` KPIs monthly for donor reporting.

---

## Visualizations Index

| Visualization | Section | File | Status |
| --- | --- | --- | --- |
| Student Enrollment Breakdown | Section 1 — Enrollment | [enrollment_breakdown.png](charts/enrollment_breakdown.png) | Included |
| Monthly Attendance Trend | Section 2 — Attendance | [attendance_trend.png](charts/attendance_trend.png) | Included |
| Attendance Rate Heatmap | Section 2 — Attendance | [attendance_heatmap.png](charts/attendance_heatmap.png) | Included |
| Exam Score Distribution | Section 5 — Performance | [performance_distribution.png](charts/performance_distribution.png) | Included |
| School Performance Comparison | Section 5 — Performance | [school_performance_comparison.png](charts/school_performance_comparison.png) | Included |
| Attendance vs. Exam Score Scatter | Section 5 — Performance | [attendance_vs_performance.png](charts/attendance_vs_performance.png) | Included |
| Aggregated School Metrics Overview | Executive Summary — Aggregated KPIs | [aggregated_metrics_overview.png](charts/aggregated_metrics_overview.png) | Included |
