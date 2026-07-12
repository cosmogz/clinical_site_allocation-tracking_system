import pandas as pd
from sqlalchemy.orm import Session
from models import Student, StudentProgram, ProgressionStatus
import io
import re

def parse_cohort(cohort_str: str):
    """
    Parses a cohort string into program, year, and trimester.
    Examples:
    "DCLM 2.1" -> Diploma, Year 2, Trimester 1
    "CLM 2.3" -> Degree, Year 2, Trimester 3
    """
    cohort_str = str(cohort_str).strip().upper()

    # Try parsing format like "DCLM 2.1" or "CLM 2.3"
    match = re.search(r'(D?CLM)\s+(\d+)\.(\d+)', cohort_str)
    if match:
        prog_code = match.group(1)
        year = int(match.group(2))
        trimester = int(match.group(3))

        program = StudentProgram.Diploma if prog_code == "DCLM" else StudentProgram.Degree
        return program, year, trimester

    # Fallback/Error handling can be added here
    raise ValueError(f"Could not parse cohort string: {cohort_str}")


def ingest_students_excel(file_content: bytes, db: Session):
    """
    Reads an Excel file and upserts students into the database.
    Expected columns (case insensitive, loose matching): "reg. number", "name", "cohort"
    """
    df = pd.read_excel(io.BytesIO(file_content))

    # Standardize column names
    col_mapping = {}
    for col in df.columns:
        col_lower = str(col).lower()
        if "reg" in col_lower and "num" in col_lower:
            col_mapping[col] = "student_id"
        elif "name" in col_lower:
            col_mapping[col] = "name"
        elif "cohort" in col_lower:
            col_mapping[col] = "cohort"

    df = df.rename(columns=col_mapping)

    required_cols = {"student_id", "name", "cohort"}
    if not required_cols.issubset(df.columns):
        raise ValueError(f"Missing required columns. Found: {list(df.columns)}")

    records_added = 0
    records_updated = 0

    for _, row in df.iterrows():
        student_id = str(row['student_id']).strip()
        name = str(row['name']).strip()
        cohort_str = str(row['cohort'])

        try:
            program, year, trimester = parse_cohort(cohort_str)
        except ValueError as e:
            print(f"Skipping row for {student_id}: {e}")
            continue

        student = db.query(Student).filter(Student.student_id == student_id).first()
        if student:
            student.name = name
            student.program = program
            student.current_year = year
            student.current_trimester = trimester
            records_updated += 1
        else:
            new_student = Student(
                student_id=student_id,
                name=name,
                program=program,
                current_year=year,
                current_trimester=trimester,
                status=ProgressionStatus.Active
            )
            db.add(new_student)
            records_added += 1

    db.commit()
    return {"added": records_added, "updated": records_updated}
