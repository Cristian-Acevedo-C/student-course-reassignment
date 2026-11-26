"""Regenerate audited SCIP references with full Git history. Run from repository root."""
import csv
import io
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

from audit import score
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
from modelo import leer_instancia

MAIN = "bab4e0e863c5cd4ce1acbca2d906363af432cd11"
SUMMARY = "4042de05cee138e62e1beb4ea72f0cd928b27fc2"
ASSIGN = "401d28baf74c4ef7d9a494a55d5455dd08d427b2"


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def parse(raw):
    data = raw.split("[ASIGNACION]", 1)[1].split("[", 1)[0].strip()
    rows = list(csv.DictReader(io.StringIO(data), delimiter=";"))
    a = {int(r["estudiante"]): int(r["curso_nuevo"]) for r in rows}
    if len(rows) != len(a):
        raise ValueError("Duplicate student")
    return a


def main(dest):
    grouped = defaultdict(list)
    statuses = Counter()
    slack = 0
    def record(name, method, status, raw, primal, dual):
        nonlocal slack
        inst = leer_instancia(ROOT / "instancias" / (name+".txt"))
        value = score(inst, parse(raw))["fo"]
        if value > primal + 1e-5 or dual > value + 1e-5:
            raise ValueError((name, method, dual, value, primal))
        if status == "optimal" and not math.isclose(dual, value, abs_tol=1e-5):
            raise ValueError((name, "certificate mismatch"))
        slack += value < primal-1e-5
        grouped[name].append((method, value, dual))
        statuses[method, status] += 1
    for path in sorted((ROOT/"Resultados").glob("sol_*.txt")):
        raw = path.read_text()
        hdr = dict(re.findall(r"^# ([^=\n]+?)\s*=\s*(.*)$", raw, re.M))
        if float(hdr["lambda_0"]) != 1 or float(hdr["lambda_1"]) != 1:
            raise ValueError("Reference weights")
        record(path.stem[4:], "main", hdr["estado_scip"], raw, float(hdr["objetivo_incumbente"]), float(hdr["dual_bound"]))
    report = git("show", SUMMARY+":resultados/experimentos_90/RESULTADOS_90_COMPLETOS.txt")
    cases = re.findall(r"CORRIDA \d+/90\n(.*?)AUDITORIA: True", report, re.S)
    if len(cases) != 90:
        raise ValueError("Historical report has changed")
    for block in cases:
        h = dict(line.split(": ", 1) for line in block.splitlines() if ": " in line)
        name, method = h["NOMBRE"], h["METODO"]
        raw = git("show", f"{ASSIGN}:entregables_txt/soluciones_L9_P3_C456/{method}/sol_{name}.txt")
        record(name, method, h["ESTADO"], raw, float(h["PRIMAL"]), float(h["DUAL"]))
    rows = []
    for name, entries in sorted(grouped.items()):
        primal = min(e[1] for e in entries)
        dual = max(e[2] for e in entries)
        if dual > primal + 1e-5:
            raise ValueError((name, "cross-run bounds"))
        rows.append(dict(instance=name, primal=primal, dual=dual, optimal=int(abs(dual-primal)<1e-5),
                         sources="|".join(x[0] for x in entries)))
    with open(dest, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    print(statuses, "unique",len(rows),"certified",sum(x["optimal"] for x in rows),"slack",slack)

if __name__ == "__main__":
    main(sys.argv[1])
