
# DA-038-W3-01 - Clean Raw Enrollment Data

## Project Description
Cleaned the raw student enrollment dataset using Python and Pandas.

## Cleaning Steps
1. Loaded sample_enrollment.csv.
2. Checked missing values.
3. Replaced missing grade values with "Unknown".
4. Converted enrollment_date to datetime format.
5. Sorted enrollment dates and removed duplicate student IDs, keeping the earliest enrollment.
6. Saved the cleaned dataset as cleaned_enrollment.csv.

## Results
- Original records: 40
- Cleaned records: 40
- Missing grade values handled: 4
- Duplicate student IDs removed: 0

## How to Run
```bash
py main.py
```
