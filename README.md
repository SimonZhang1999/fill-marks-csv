# Exam Mark CSV Filler

This repository contains a Python script for filling an exam-mark upload CSV using marks from an XLSX marking spreadsheet.

The script was designed for cases where the marking spreadsheet and the system CSV contain the same students but in different orders. It matches students by ID, fills the relevant mark columns, inserts missing question columns when required, and produces an audit file for checking unmatched rows.

## Files

- `fill_marks_csv.py`  
  Main Python script.

- `grades.xlsx`  
  Input marking spreadsheet. This file should contain the final marks awarded during marking.

- `34238_LC Artificial Intelligence 1.csv`  
  Input system CSV file downloaded from the submission/marking system.

- `34238_LC_Artificial_Intelligence_1_marks_filled.csv`  
  Output CSV file with marks filled in.

- `34238_LC_Artificial_Intelligence_1_marks_filled_audit.txt`  
  Audit file listing the column mapping, number of matched rows, and any unmatched students.

## What the Script Does

The script:

1. reads marks from the XLSX marking spreadsheet;
2. reads the system CSV while preserving any preamble lines before the header;
3. matches students using `SIS ID` from the XLSX file and `University ID` from the CSV file;
4. normalizes IDs before matching, including removing an optional `EXAM` prefix and keeping digits only;
5. fills the CSV mark columns according to the predefined mapping;
6. inserts `Question 2d` and `Question 2e` before `Question 3a` if these columns are missing from the CSV;
7. writes a filled CSV file;
8. writes an audit file for manual checking.

## Required Input Columns

### XLSX File

The XLSX file must contain the following columns:

```text
SIS ID
mark
Q1 grade
Q2 grade
Q3 grade
Q4 grade
Q5 grade
Q6 grade
Q7 grade
Q8 grade
Q9 grade
Q10 grade
Q11 grade
```

### CSV File

The CSV file must contain a header row starting with:

```text
University ID
```

The script automatically detects this header row, even if the CSV has several preamble lines above it.

The CSV should contain the following mark columns, or at least enough columns for the script to insert the missing ones:

```text
Exam Mark
Question 1a
Question 1b
Question 1c
Question 2a
Question 2b
Question 2c
Question 3a
Question 3b
Question 3c
```

If `Question 2d` and `Question 2e` are missing, the script inserts them before `Question 3a`.

## Column Mapping

The script uses the following mapping:

| CSV column | XLSX column |
|---|---|
| `Exam Mark` | `mark` |
| `Question 1a` | `Q1 grade` |
| `Question 1b` | `Q2 grade` |
| `Question 1c` | `Q3 grade` |
| `Question 2a` | `Q4 grade` |
| `Question 2b` | `Q5 grade` |
| `Question 2c` | `Q6 grade` |
| `Question 2d` | `Q7 grade` |
| `Question 2e` | `Q8 grade` |
| `Question 3a` | `Q9 grade` |
| `Question 3b` | `Q10 grade` |
| `Question 3c` | `Q11 grade` |

## Installation

The script requires Python 3 and `pandas`.

Install the required dependency with:

```bash
pip install pandas openpyxl
```

`openpyxl` is required by `pandas` to read `.xlsx` files.

## Usage

Run the script from the command line:

```bash
python3 fill_marks_csv.py \
  --xlsx grades.xlsx \
  --csv "34238_LC Artificial Intelligence 1.csv" \
  --out "34238_LC_Artificial_Intelligence_1_marks_filled.csv" \
  --audit "34238_LC_Artificial_Intelligence_1_marks_filled_audit.txt"
```

## Output

After running the script, two files are generated:

### Filled CSV

```text
34238_LC_Artificial_Intelligence_1_marks_filled.csv
```

This is the CSV file to upload to the system after manual checking.

### Audit File

```text
34238_LC_Artificial_Intelligence_1_marks_filled_audit.txt
```

This file records:

- input and output filenames;
- the column mapping used;
- the number of rows in the CSV;
- the number of valid student IDs in the XLSX;
- the number of matched rows filled;
- CSV rows without matching XLSX marks;
- XLSX rows not used in the CSV.

Please review this audit file before uploading the filled CSV.

## Matching Rule

Students are matched by comparing:

```text
CSV University ID  <->  XLSX SIS ID
```

Before matching, IDs are normalized by:

1. removing an optional `EXAM` prefix;
2. removing non-digit characters;
3. converting Excel-style numeric strings such as `1234567.0` to `1234567`.

Examples:

| Raw ID | Normalized ID |
|---|---|
| `EXAM1234567` | `1234567` |
| `1234567.0` | `1234567` |
| `1234567` | `1234567` |

## Important Notes

- The script does **not** fill unmatched students with zero.
- Unmatched CSV rows are left blank and listed in the audit file.
- This is intentional, because unmatched rows may correspond to absent students, external sits, resits, or students not present in the marking spreadsheet.
- Always check the audit file carefully before uploading the final CSV.
- The script raises an error if duplicate `SIS ID` values are found in the XLSX file after normalization, because duplicate IDs could lead to incorrect mark assignment.

## Example Workflow

1. Download the system CSV.
2. Export or prepare the XLSX marking spreadsheet.
3. Place both files in the same folder as `fill_marks_csv.py`.
4. Run the script.
5. Open the audit file and check unmatched rows.
6. Open the filled CSV and spot-check several students.
7. Upload the filled CSV to the system.

## License

This script is provided for internal marking and administrative use. Please review and adapt it as needed before use in other modules or systems.
