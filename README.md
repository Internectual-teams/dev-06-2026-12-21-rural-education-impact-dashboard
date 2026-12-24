# DA-038-W3-02 - Clean Raw Attendance and Performance Data

> As a data analyst, I want to clean the raw attendance and performance data so that it is accurate and ready for aggregation.

## Acceptance criteria
- [ ] Scripts successfully read `sample_attendance.csv` and `sample_performance.csv`.
- [ ] Missing `attended_hours` in attendance data are handled (e.g., replaced with 0 or average).
- [ ] `attendance_date` column is converted to datetime objects.
- [ ] Invalid scores in performance data (score > max_score) are corrected (e.g., set to max_score).
- [ ] Both cleaned datasets are saved to `cleaned_attendance.csv` and `cleaned_performance.csv`.
- [ ] Extension: Add validation to ensure `attended_hours` is not negative.

## Notes
Explain your approach, decisions and how to run the code here.
