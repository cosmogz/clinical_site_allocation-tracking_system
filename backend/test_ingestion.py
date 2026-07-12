import pytest
from ingestion import parse_cohort
from models import StudentProgram

def test_parse_cohort():
    assert parse_cohort("DCLM 2.1") == (StudentProgram.Diploma, 2, 1)
    assert parse_cohort("CLM 2.3") == (StudentProgram.Degree, 2, 3)
    assert parse_cohort("dclm 1.2") == (StudentProgram.Diploma, 1, 2)
    assert parse_cohort(" clm  3.1 ") == (StudentProgram.Degree, 3, 1)

if __name__ == "__main__":
    test_parse_cohort()
    print("Ingestion parsing tests passed!")
