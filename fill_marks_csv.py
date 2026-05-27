#!/usr/bin/env python3
"""
Fill the exam-mark CSV using grades from an XLSX marking spreadsheet.

Expected inputs:
  1) grades.xlsx
     Columns required:
       SIS ID, mark, Q1 grade, ..., Q11 grade

  2) system CSV
     Has a few preamble lines, then a header containing "University ID".
     The CSV originally has Question 2a--2c only; this script inserts
     Question 2d and Question 2e before Question 3a if they are missing.

Matching rule:
  CSV "University ID" is matched against XLSX "SIS ID" after normalisation.
  Normalisation removes an optional EXAM prefix and keeps digits only.

Column mapping:
  Exam Mark   <- mark
  Question 1a <- Q1 grade
  Question 1b <- Q2 grade
  Question 1c <- Q3 grade
  Question 2a <- Q4 grade
  Question 2b <- Q5 grade
  Question 2c <- Q6 grade
  Question 2d <- Q7 grade
  Question 2e <- Q8 grade
  Question 3a <- Q9 grade
  Question 3b <- Q10 grade
  Question 3c <- Q11 grade

Usage:
  python3 fill_marks_csv.py \
      --xlsx grades.xlsx \
      --csv "34238_LC Artificial Intelligence 1.csv" \
      --out filled.csv \
      --audit audit.txt
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path
from typing import Dict, List, Tuple

import pandas as pd


MARK_MAPPING: Dict[str, str] = {
    "Exam Mark": "mark",
    "Question 1a": "Q1 grade",
    "Question 1b": "Q2 grade",
    "Question 1c": "Q3 grade",
    "Question 2a": "Q4 grade",
    "Question 2b": "Q5 grade",
    "Question 2c": "Q6 grade",
    "Question 2d": "Q7 grade",
    "Question 2e": "Q8 grade",
    "Question 3a": "Q9 grade",
    "Question 3b": "Q10 grade",
    "Question 3c": "Q11 grade",
}

REQUIRED_XLSX_COLUMNS = ["SIS ID", *MARK_MAPPING.values()]


def normalize_student_id(value: object) -> str:
    """Return a comparable numeric student ID string.

    Handles IDs such as 2557187, "2557187", "EXAM2557187".
    """
    if pd.isna(value):
        return ""
    text = str(value).strip()
    text = re.sub(r"^EXAM", "", text, flags=re.IGNORECASE)
    # Excel sometimes reads numeric IDs as e.g. 2557187.0
    if re.fullmatch(r"\d+\.0", text):
        text = text[:-2]
    digits = re.sub(r"\D", "", text)
    return digits


def format_mark(value: object) -> str:
    """Format marks cleanly while preserving blank values.

    Integers are written without .0; other decimals are written compactly.
    """
    if pd.isna(value):
        return ""
    text = str(value).strip()
    if text == "":
        return ""
    try:
        num = float(text)
    except ValueError:
        return text
    if num.is_integer():
        return str(int(num))
    return (f"{num:.10f}").rstrip("0").rstrip(".")


def find_csv_header_row(csv_path: Path) -> Tuple[List[str], int]:
    """Return preamble lines and the zero-based header row index."""
    lines = csv_path.read_text(encoding="utf-8-sig").splitlines(keepends=True)
    for idx, line in enumerate(lines):
        parsed = next(csv.reader([line]))
        if parsed and parsed[0].strip() == "University ID":
            return lines[:idx], idx
    raise ValueError("Could not find CSV header row starting with 'University ID'.")


def load_grades(xlsx_path: Path) -> pd.DataFrame:
    grades = pd.read_excel(xlsx_path, dtype=str)

    missing = [col for col in REQUIRED_XLSX_COLUMNS if col not in grades.columns]
    if missing:
        raise ValueError(f"XLSX is missing required columns: {missing}")

    grades = grades.copy()
    grades["_match_id"] = grades["SIS ID"].map(normalize_student_id)
    grades = grades[grades["_match_id"] != ""]

    duplicated = grades[grades["_match_id"].duplicated(keep=False)]
    if not duplicated.empty:
        dup_ids = sorted(duplicated["_match_id"].unique())
        raise ValueError(
            "Duplicate SIS IDs found in XLSX after normalisation: " + ", ".join(dup_ids[:20])
        )

    return grades.set_index("_match_id", drop=False)


def insert_missing_question_columns(csv_df: pd.DataFrame) -> pd.DataFrame:
    """Insert Question 2d and Question 2e before Question 3a when absent."""
    df = csv_df.copy()
    for col in ["Question 2d", "Question 2e"]:
        if col not in df.columns:
            if "Question 3a" not in df.columns:
                raise ValueError("Cannot insert Q2d/Q2e because 'Question 3a' is missing.")
            insert_at = df.columns.get_loc("Question 3a")
            df.insert(insert_at, col, "")
    return df


def fill_marks(xlsx_path: Path, csv_path: Path, out_path: Path, audit_path: Path) -> None:
    preamble, header_row = find_csv_header_row(csv_path)
    grades = load_grades(xlsx_path)

    csv_df = pd.read_csv(csv_path, skiprows=header_row, dtype=str, keep_default_na=False)
    if "University ID" not in csv_df.columns:
        raise ValueError("CSV is missing 'University ID'.")

    csv_df = insert_missing_question_columns(csv_df)

    matched_ids: List[str] = []
    unmatched_csv_rows: List[str] = []

    for row_idx, row in csv_df.iterrows():
        csv_id = normalize_student_id(row["University ID"])
        if csv_id in grades.index:
            matched_ids.append(csv_id)
            grade_row = grades.loc[csv_id]
            for csv_col, xlsx_col in MARK_MAPPING.items():
                csv_df.at[row_idx, csv_col] = format_mark(grade_row[xlsx_col])
        else:
            unmatched_csv_rows.append(
                f"CSV row {row_idx + 1}: University ID={row.get('University ID', '')}, "
                f"Name={row.get('First name', '')} {row.get('Last name', '')}, "
                f"Comments={row.get('Comments', '')}"
            )

    matched_set = set(matched_ids)
    unmatched_xlsx_ids = [sid for sid in grades.index.tolist() if sid not in matched_set]

    # Write CSV while preserving the original preamble above the header.
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        f.writelines(preamble)
        csv_df.to_csv(f, index=False, lineterminator="\n", quoting=csv.QUOTE_MINIMAL)

    audit_lines = [
        "Mark filling audit",
        "==================",
        f"XLSX file: {xlsx_path}",
        f"CSV file:  {csv_path}",
        f"Output:    {out_path}",
        "",
        "Column mapping:",
    ]
    for csv_col, xlsx_col in MARK_MAPPING.items():
        audit_lines.append(f"  {csv_col} <- {xlsx_col}")
    audit_lines.extend(
        [
            "",
            f"Rows in CSV: {len(csv_df)}",
            f"Rows in XLSX with valid SIS ID: {len(grades)}",
            f"Matched rows filled: {len(matched_ids)}",
            f"CSV rows without matching XLSX marks: {len(unmatched_csv_rows)}",
            f"XLSX rows not used in CSV: {len(unmatched_xlsx_ids)}",
            "",
            "CSV rows without matching XLSX marks:",
        ]
    )
    audit_lines.extend(unmatched_csv_rows if unmatched_csv_rows else ["  None"])
    audit_lines.extend(["", "XLSX rows not used in CSV:"])
    audit_lines.extend(unmatched_xlsx_ids if unmatched_xlsx_ids else ["  None"])

    audit_path.write_text("\n".join(audit_lines) + "\n", encoding="utf-8")

    print(f"Done. Filled {len(matched_ids)} matched rows.")
    print(f"Output CSV: {out_path}")
    print(f"Audit file: {audit_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill marks from XLSX into system CSV.")
    parser.add_argument("--xlsx", required=True, type=Path, help="Input XLSX marking spreadsheet")
    parser.add_argument("--csv", required=True, type=Path, help="Input system CSV file")
    parser.add_argument("--out", required=True, type=Path, help="Output filled CSV file")
    parser.add_argument("--audit", required=True, type=Path, help="Output audit TXT file")
    args = parser.parse_args()

    fill_marks(args.xlsx, args.csv, args.out, args.audit)


if __name__ == "__main__":
    main()
