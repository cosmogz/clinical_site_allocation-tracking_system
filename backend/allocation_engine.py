from ortools.sat.python import cp_model
from typing import List, Dict, Set, Tuple

def run_allocation_engine(
    students_list: List[Dict],
    sites_list: List[Dict],
    history_list: Set[Tuple[str, int]],
    site_eligibility_list: List[Dict]
):
    """
    students_list: List of dicts (id, program, current_year, current_trimester)
    sites_list: List of dicts (id, name, capacity, priority, level)
    history_list: Set of tuples (student_id, site_id) representing past allocations
    site_eligibility_list: List of dicts (site_id, program, year, trimester)
    """
    model = cp_model.CpModel()

    # 1. Variables: x[s, h] = 1 if student s is assigned to site h
    x = {}
    for s in students_list:
        for h in sites_list:
            x[s['id'], h['id']] = model.NewBoolVar(f"x_{s['id']}_{h['id']}")

    # 2. Hard Constraint: Every student must have exactly 1 site allocated
    for s in students_list:
        model.AddExactlyOne(x[s['id'], h['id']] for h in sites_list)

    # 3. Hard Constraint: Absolute Capacity Lock
    for h in sites_list:
        model.Add(sum(x[s['id'], h['id']] for s in students_list) <= h['capacity'])

    # 4. Hard Constraint: Historical Exclusion (No Repeats)
    for s in students_list:
        for h in sites_list:
            if (s['id'], h['id']) in history_list:
                model.Add(x[s['id'], h['id']] == 0)

    # 5. Hard Constraint: Site Eligibility
    # Build lookup for fast checking
    eligibility_map = {}
    for rule in site_eligibility_list:
        key = (rule['site_id'], rule['program'], rule['year'], rule['trimester'])
        eligibility_map[key] = True

    for s in students_list:
        for h in sites_list:
            is_eligible = eligibility_map.get((h['id'], s['program'], s['current_year'], s['current_trimester']), False)
            if not is_eligible:
                model.Add(x[s['id'], h['id']] == 0)

    # 6. Objectives & Soft Constraints
    objective_terms = []

    # Priority Site Pref
    for s in students_list:
        for h in sites_list:
            weight = 10 if h['priority'] == 1 else 1
            objective_terms.append(x[s['id'], h['id']] * weight)

    # Soft Constraint: Cohort Isolation (Avoid mixing Diploma and Degree)
    # We penalize if a site has both Diploma and Degree students.
    isolation_penalties = []
    for h in sites_list:
        # Check if site has Diploma students
        has_diploma = model.NewBoolVar(f"has_diploma_{h['id']}")
        diploma_students = [s for s in students_list if s['program'] == 'Diploma']
        if diploma_students:
            model.AddMaxEquality(has_diploma, [x[s['id'], h['id']] for s in diploma_students])
        else:
            model.Add(has_diploma == 0)

        # Check if site has Degree students
        has_degree = model.NewBoolVar(f"has_degree_{h['id']}")
        degree_students = [s for s in students_list if s['program'] == 'Degree']
        if degree_students:
            model.AddMaxEquality(has_degree, [x[s['id'], h['id']] for s in degree_students])
        else:
            model.Add(has_degree == 0)

        # Both flags true means mixing
        is_mixed = model.NewBoolVar(f"is_mixed_{h['id']}")
        # is_mixed AND logic: is_mixed == 1 iff has_diploma == 1 AND has_degree == 1
        model.AddBoolAnd([has_diploma, has_degree]).OnlyEnforceIf(is_mixed)
        model.AddBoolOr([has_diploma.Not(), has_degree.Not()]).OnlyEnforceIf(is_mixed.Not())

        # Arbitrary penalty weight to heavily discourage mixing
        objective_terms.append(is_mixed * -50)

    model.Maximize(sum(objective_terms))

    solver = cp_model.CpSolver()
    # Set time limit so it doesn't hang forever on complex real datasets
    solver.parameters.max_time_in_seconds = 60.0
    status = solver.Solve(model)

    return parse_solver_outputs(status, solver, x, students_list, sites_list)

def parse_solver_outputs(status, solver, x_vars, students_list, sites_list):
    if status == cp_model.OPTIMAL or status == cp_model.FEASIBLE:
        allocations = []
        for s in students_list:
            for h in sites_list:
                if solver.Value(x_vars[s['id'], h['id']]) == 1:
                    allocations.append({
                        "student_id": s['id'],
                        "site_id": h['id']
                    })
        return {
            "success": True,
            "status": "OPTIMAL" if status == cp_model.OPTIMAL else "FEASIBLE",
            "allocations": allocations
        }
    else:
        return {
            "success": False,
            "status": "INFEASIBLE" if status == cp_model.INFEASIBLE else "UNKNOWN",
            "allocations": []
        }
