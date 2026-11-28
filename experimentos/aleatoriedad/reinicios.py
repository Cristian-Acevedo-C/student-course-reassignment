"""Reinicios de la mejora a igual numero total de intentos (protocolo: docs/PROTOCOLO_REINICIOS.md).

Construye D una vez y aplica R mejoras independientes desde D, cada una con W/R intentos; se queda con la mejor.
R = 1 con W = 250.000 reproduce exactamente A = 1 de la etapa 2 (misma semilla de mejora).
Uso: python reinicios.py <salida> --index i      (una instancia; para arreglos de SLURM)
     python reinicios.py <salida> --consolidate
"""
import argparse, csv, json, os, sqlite3, sys, tempfile, time
from pathlib import Path

from run import ROOT, HERE, atomic, digest, hardware, seed
from audit import score
from engine import Problem, construct, improve
from modelo import leer_instancia

MASTER = 20261126
BUDGETS = (250_000, 1_000_000)
RESTARTS = (1, 2, 5, 10)
REPS = 5


def config():
    ids = sorted(p.stem for p in (ROOT / "instancias").glob("c_n_*.txt"))
    files = [HERE / "reinicios.py", HERE / "run.py", HERE / "engine.py", HERE / "audit.py", ROOT / "src/modelo.py"]
    return dict(experiment="reinicios-mejora", master=MASTER, budgets=list(BUDGETS), restarts=list(RESTARTS), reps=REPS,
                instances={i: digest(ROOT / "instancias" / (i + ".txt")) for i in ids},
                code={p.name: digest(p) for p in files})


def specs(cfg):
    for w in cfg["budgets"]:
        for r in cfg["restarts"]:
            for rep in range(1, cfg["reps"] + 1):
                yield [w, r, rep]


def one(p, cfg, spec, d_assignment, d_values):
    w, r, rep = spec
    name = p.raw["nombre"]
    start, wall = time.process_time(), time.perf_counter()
    best = best_scaled = winner = None
    trayectoria, work, stops = [], 0, []
    for k in range(r):
        s = seed(cfg["master"], "improve", name, rep) if k == 0 else seed(cfg["master"], "reinicio", name, rep, k)
        res = improve(p, d_assignment, s, w // r)
        a = res.pop("assignment"); tracked = res.pop("tracked")
        v = score(p.raw, a)                      # audita restricciones duras; falla si hay violacion
        if tracked != v["fo_scaled"]:
            raise ValueError("Incremental score divergence")
        trayectoria.append(v["fo"]); work += res["work"]; stops.append(res["stop"])
        if best is None or v["fo_scaled"] < best_scaled:
            best, best_scaled, winner, bv = a, v["fo_scaled"], k, v
        if res["stop"] == "certificate":
            break
    return dict(instance=name, L=p.raw["L"], P=p.raw["P"], C=p.m, replica=int(name.split("_")[-1]), budget=w, R=r, rep=rep,
                feasible=1, fo=bv["fo"], f1=bv["f1"], T=bv["T"], analytic_lb=bv["analytic_lb"],
                certified=int(abs(bv["fo"] - bv["analytic_lb"]) < 1e-5), entry_fo=d_values["fo"], winner=winner,
                restarts_run=len(trayectoria), restart_fo=trayectoria, work=work, stops=stops,
                cpu_total=time.process_time() - start, wall_total=time.perf_counter() - wall)


def run_instance(name, cfg, out):
    path = ROOT / "instancias" / (name + ".txt")
    if digest(path) != cfg["instances"][name]:
        raise ValueError("Input changed")
    p = Problem(leer_instancia(path))
    meta = hardware(); key = str(seed(meta))
    atomic(out / ("host-" + key + ".json"), json.dumps(meta, indent=2).encode())
    d = construct(p, "D", seed(cfg["master"], "construct", 2, name, "D", 1, 0))
    if d.status != "ok":
        raise ValueError(f"D falla en {name}")
    dv = score(p.raw, d.assignment)
    db = sqlite3.connect(out / (name + ".sqlite"), timeout=90)
    db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
    try:
        for spec in specs(cfg):
            k = json.dumps(spec)
            if db.execute("SELECT 1 FROM runs WHERE id=?", (k,)).fetchone():
                continue
            row = one(p, cfg, spec, d.assignment, dv); row["host_record"] = key
            with db:
                db.execute("INSERT OR IGNORE INTO runs VALUES (?,?)", (k, json.dumps(row, allow_nan=False)))
    finally:
        db.close()


def consolidate(out):
    cfg = json.loads((out / "manifest.json").read_text()); esperadas = {json.dumps(s) for s in specs(cfg)}
    filas = []
    for name in cfg["instances"]:
        with sqlite3.connect(out / (name + ".sqlite")) as db:
            got = dict(db.execute("SELECT id, data FROM runs"))
        if set(got) != esperadas:
            raise ValueError(f"Incompleto: {name} {len(got)}/{len(esperadas)}")
        filas += [json.loads(got[k]) for k in sorted(got)]
    keys = sorted({k for f in filas for k in f})
    fd, tmp = tempfile.mkstemp(dir=out)
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=keys); wr.writeheader()
        for x in filas:
            wr.writerow({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in x.items()})
    os.replace(tmp, out / "individual.csv")
    print("filas", len(filas))


def main():
    a = argparse.ArgumentParser(); a.add_argument("out", type=Path); a.add_argument("--index", type=int)
    a.add_argument("--consolidate", action="store_true"); a.add_argument("--instances", nargs="+")
    args = a.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    cfg = config()
    if args.instances:
        cfg["instances"] = {i: cfg["instances"][i] for i in args.instances}
    mf = out / "manifest.json"
    if mf.exists():
        if json.loads(mf.read_text()) != cfg:
            raise ValueError("El manifiesto existente no coincide con esta configuracion")
    else:
        atomic(mf, json.dumps(cfg, indent=1).encode())
    if args.consolidate:
        return consolidate(out)
    names = list(cfg["instances"])
    todo = [names[args.index]] if args.index is not None else names
    for n in todo:
        run_instance(n, cfg, out)


if __name__ == "__main__":
    main()
