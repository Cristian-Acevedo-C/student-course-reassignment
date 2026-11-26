"""Independent scoring from the repository reader's 1-based student and course IDs."""
from collections import Counter


def score(inst, assignment):
    students = inst["estudiantes"]
    courses = inst["cursos"]
    if set(assignment) != set(students) or not set(assignment.values()) <= set(courses):
        raise ValueError("Incomplete assignment, unknown student or course")
    m = len(courses)
    count = Counter(assignment.values())
    violations = [("capacity", c) for c in courses if count[c] > inst["capacidad"][c]]
    violations += [("separation", a, b) for a, b in inst["separaciones"] if assignment[a] == assignment[b]]
    for group in inst["grupos_genero"]:
        g = Counter(assignment[i] for i in students if students[i]["genero"] == group)
        if max(g[c] for c in courses) - min(g[c] for c in courses) > inst["delta_genero"]:
            violations.append(("gender", group))
    for origin, minimum in inst["alpha"].items():
        o = Counter(assignment[i] for i in students if students[i]["origen"] == origin)
        violations += [("origin", origin, c) for c in courses if o[c] < minimum]
    if violations:
        raise ValueError(f"Hard constraint violation: {violations}")
    f1 = sum(all(assignment[i] != assignment[j] for j in inst["preferencias"].get(i, [])) for i in students)
    parts, lower = {}, []
    for k in inst["criterios"]:
        q = Counter((assignment[i], e[k]) for i, e in students.items())
        totals = Counter(e[k] for e in students.values())
        parts[k] = sum(abs(m*q[c, level] - totals[level]) for c in courses for level in inst["niveles"])
        residues = [totals[level] % m for level in inst["niveles"]]
        lower.append(sum(2*r*(m-r) for r in residues))
    t = max(parts.values())
    return dict(f1=f1, T=t/m, fo=f1+t/m, fo_scaled=f1*m+t, analytic_lb=max(lower)/m,
                **{f"F_{k}": v/m for k, v in parts.items()})
