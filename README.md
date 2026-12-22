# DA-038-W3-01 - Clean Raw Enrollment Data

> As a data analyst, I want to clean the raw student enrollment data so that it is accurate and ready for aggregation.

## Acceptance criteria
- [ ] The script successfully reads `sample_enrollment.csv`.
- [ ] Missing values in the `grade` column are handled (e.g., replaced with a placeholder like 'Unknown' or imputed if appropriate).
- [ ] The `enrollment_date` column is converted to a datetime format.
- [ ] Duplicate `student_id` entries are removed, keeping the earliest enrollment if duplicates exist.
- [ ] The cleaned data is saved to `cleaned_enrollment.csv` with the same columns.
- [ ] Extension: Implement a check to ensure `score` and `max_score` in performance data are non-negative.

## Notes
Explain your approach, decisions and how to run the code here.
