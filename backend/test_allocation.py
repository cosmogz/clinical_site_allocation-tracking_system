from allocation_engine import run_allocation_engine

def test_engine_basic():
    students = [
        {"id": "S1", "program": "Diploma", "current_year": 2, "current_trimester": 1},
        {"id": "S2", "program": "Degree", "current_year": 2, "current_trimester": 3},
    ]
    sites = [
        {"id": 1, "name": "Site A", "capacity": 1, "priority": 1, "level": "Junior"},
        {"id": 2, "name": "Site B", "capacity": 1, "priority": 1, "level": "Senior"},
    ]

    eligibility = [
        {"site_id": 1, "program": "Diploma", "year": 2, "trimester": 1},
        {"site_id": 2, "program": "Degree", "year": 2, "trimester": 3},
    ]

    history = set()

    result = run_allocation_engine(students, sites, history, eligibility)
    assert result["success"] == True
    assert len(result["allocations"]) == 2
    print("Basic Engine Test Passed!")

if __name__ == "__main__":
    test_engine_basic()
