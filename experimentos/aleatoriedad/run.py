"""One SQLite checkpoint per instance, individual rows and assignments, local/SLURM."""
import argparse
import csv
import hashlib
import importlib.metadata
import itertools
import json
import os
import platform
import random
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from audit import score
from engine import METHODS, Problem, construct, improve
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/"src"))
from modelo import leer_instancia

PILOT = ("c_n_9_l_3_s_4_i_0","c_n_18_l_5_s_4_i_1","c_n_27_l_7_s_5_i_2","c_n_36_l_3_s_7_i_3")
STARTS = (1,2,4,6,10,20,50,100)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seed(*args):
    msg = json.dumps(args, separators=(",",":")).encode()
    return int.from_bytes(hashlib.sha256(msg).digest()[:8], "big")


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        name = f.name
    os.replace(name, path)


def manifest(args):
    ids = list(PILOT) if args.scope == "pilot" else sorted(p.stem for p in (ROOT/"instancias").glob("c_n_*.txt"))
    ids = args.instances or ids
    if len(ids) != len(set(ids)) or not set(ids) <= {p.stem for p in (ROOT/"instancias").glob("*.txt")}:
        raise ValueError("Unknown or duplicate instance")
    methods = args.methods or list(METHODS)
    starts = sorted(set(args.starts or ([1,2] if args.scope == "pilot" else STARTS)))
    if len(set(methods)) != len(methods) or any(a < 1 for a in starts):
        raise ValueError("Invalid treatments")
    if args.stage == 2 and 1 not in starts:
        raise ValueError("Include the A=1 control")
    reps = args.reps if args.reps is not None else (2 if args.scope=="pilot" else (100 if args.stage==1 else 5))
    if min(reps, args.work, args.seconds, args.workers) <= 0:
        raise ValueError("Repetitions, workers and budgets must be positive")
    return dict(stage=args.stage, scope=args.scope, instances={i:digest(ROOT/"instancias"/(i+".txt")) for i in ids},
                methods=methods, reps=reps, starts=starts, master=args.seed, work=args.work,
                seconds=args.seconds, budgets=args.budgets, weights=[1,1], engine="experimental-nov26",
                python=platform.python_version(),
                code={p.name:digest(p) for p in [HERE/"run.py",HERE/"engine.py",HERE/"audit.py",HERE/"scip.csv",ROOT/"src/modelo.py"]})


def specs(m):
    if m["stage"] == 1:
        for method in m["methods"]:
            for rep in range(1, (1 if method=="D" else m["reps"])+1):
                yield method,rep,1,"construct"
    else:
        for budget in m["budgets"]:
            for rep in range(1,m["reps"]+1):
                yield "D",rep,1,budget
                for method in m["methods"]:
                    if method != "D":
                        for a in m["starts"]:
                            if a > 1:
                                yield method,rep,a,budget


def hardware():
    cpu = platform.processor()
    path = Path("/proc/cpuinfo")
    if not cpu and path.exists():
        cpu = next((s.split(":",1)[1].strip() for s in path.read_text().splitlines() if s.startswith("model name")), "")
    return dict(host=socket.gethostname(), os=platform.platform(), cpu=cpu, machine=platform.machine(),
                available_cpus=len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else os.cpu_count(),
                python=sys.version, job=os.getenv("SLURM_JOB_ID"), task=os.getenv("SLURM_ARRAY_TASK_ID"),
                packages={d.metadata["Name"]:d.version for d in importlib.metadata.distributions() if d.metadata["Name"]})


def read_refs():
    with (HERE/"scip.csv").open() as stream:
        return {r["instance"]:r for r in csv.DictReader(stream)}


def one(p, cfg, spec, ref):
    method, rep, a, budget = spec
    name = p.raw["nombre"]
    start = time.process_time()
    wall = time.perf_counter()
    deadline = start+cfg["seconds"] if budget=="cpu" else None
    best = None
    best_score = {}
    winner = None
    blocked = transfers = skips = turns = failed = attempts = 0
    laststatus = "failure"
    seeds = []
    for ix in range(a):
        if deadline is not None and time.process_time() >= deadline:
            laststatus = "budget"
            break
        use = "D" if cfg["stage"]==2 and ix==0 else method
        s = seed(cfg["master"],"construct",cfg["stage"], name, use, rep, ix)
        seeds.append(s)
        candidate = construct(p,use,s,deadline)
        attempts += 1
        laststatus = candidate.status
        blocked += candidate.blocks
        transfers += candidate.transfers
        skips += candidate.window_skips
        turns += candidate.turns
        if candidate.status != "ok":
            failed += int(candidate.status=="failure")
            continue
        values = score(p.raw,candidate.assignment)
        # CPU budget includes validating the initial assignment.
        if deadline is not None and time.process_time() > deadline:
            laststatus = "budget"
            break
        if best is None or values["fo_scaled"] < best_score["fo_scaled"]:
            best, best_score, winner = candidate.assignment, values, ix
    construction_cpu = time.process_time()-start
    construction_wall = time.perf_counter()-wall
    improvement_seed = seed(cfg["master"], "improve",name,rep)
    row = dict(instance=name,L=p.raw["L"],P=p.raw["P"],C=p.m,replica=int(name.split("_")[-1]),
               method=method,rep=rep,A=a,budget=budget,status="ok" if best is not None else laststatus,
               feasible=int(best is not None),blocks=blocked,transfers=transfers,turns=turns,window_skips=skips,
               starts_attempted=attempts,start_failures=failed,winner=winner,construction_seeds=seeds,
               improvement_seed=improvement_seed if cfg["stage"]==2 else None,
               construction_cpu=construction_cpu,construction_wall=construction_wall,
               entry_fo=best_score.get("fo"),entry_assignment=best if cfg["stage"]==2 else None,
               work=0,improvements=0,lateral=0,stop=laststatus,improvement_cpu=0.,improvement_wall=0.)
    if best is not None:
        if cfg["stage"]==2:
            t,w = time.process_time(),time.perf_counter()
            result = improve(p,best,improvement_seed,cfg["work"] if budget=="work" else sys.maxsize,deadline)
            row["improvement_cpu"],row["improvement_wall"] = time.process_time()-t,time.perf_counter()-w
            best = result.pop("assignment")
            tracked = result.pop("tracked")
            best_score = score(p.raw,best)
            if tracked != best_score["fo_scaled"]:
                raise ValueError("Incremental score divergence")
            row.update(result)
        row.update(best_score)
        fo = best_score["fo"]
        lb = max(p.lower/p.m, float(ref["dual"]) if ref else 0.)
        ub = float(ref["primal"]) if ref else None
        if fo < lb-1e-5:
            raise ValueError("Inconsistent lower bound")
        optimal = bool(ref and int(ref["optimal"]))
        row.update(lb=lb, prior_primal=ub, prior_optimum=ub if optimal else None,
                   delta_primal=fo-ub if ref else None,
                   delta_primal_pct=100*(fo-ub)/abs(ub) if ub else None,gap_opt=fo-ub if optimal else None,
                   gap_opt_pct=100*(fo-ub)/abs(ub) if optimal and ub else None,
                   gap_lb=fo-lb,gap_lb_pct=100*(fo-lb)/abs(lb) if lb else None,
                   certified=int(abs(fo-lb) < 1e-5),assignment=best)
    row["cpu_total"] = time.process_time()-start
    row["wall_total"] = time.perf_counter()-wall
    row["overrun_cpu"] = max(0.,row["cpu_total"]-cfg["seconds"]) if deadline else None
    return row


def get_store(out, name):
    db = sqlite3.connect(out/(name+".sqlite"),timeout=90)
    db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, data TEXT NOT NULL)")
    return db


def run_instance(name, cfg, out):
    path = ROOT/"instancias"/(name+".txt")
    if digest(path) != cfg["instances"][name]:
        raise ValueError("Input changed")
    p = Problem(leer_instancia(path))
    ref = read_refs().get(name)
    meta = hardware()
    machine_key = str(seed(meta))
    atomic(out/("host-"+machine_key+".json"),json.dumps(meta,indent=2).encode())
    db = get_store(out,name)
    tasks = list(specs(cfg))
    random.Random(seed(cfg["master"],name,"order")).shuffle(tasks)
    try:
        for spec in tasks:
            key = json.dumps(spec)
            if db.execute("SELECT 1 FROM runs WHERE id=?",(key,)).fetchone():
                continue
            row = one(p,cfg,spec,ref)
            row["host_record"] = machine_key
            with db:
                db.execute("INSERT OR IGNORE INTO runs VALUES (?,?)",(key,json.dumps(row,allow_nan=False)))
    finally:
        db.close()
    return name


def consolidate(out):
    cfg = json.loads((out/"manifest.json").read_text())
    expected = {json.dumps(s) for s in specs(cfg)}
    keys = set()
    def rows():
        for name in cfg["instances"]:
            path = out/(name+".sqlite")
            if not path.exists():
                raise ValueError(f"Missing checkpoint: {name}")
            with sqlite3.connect(path) as db:
                actual = {x[0] for x in db.execute("SELECT id FROM runs")}
                if expected != actual:
                    raise ValueError(f"Incomplete or unexpected rows: {name}, {len(actual)}/{len(expected)}")
                for (data,) in db.execute("SELECT data FROM runs ORDER BY id"):
                    yield json.loads(data)
    for r in rows():
        keys.update(r)
    fd, tmp = tempfile.mkstemp(dir=out)
    try:
        with os.fdopen(fd,"w",newline="",encoding="utf-8") as f:
            w = csv.DictWriter(f,fieldnames=sorted(keys))
            w.writeheader()
            for r in rows():
                w.writerow({k:json.dumps(v,separators=(",",":")) if isinstance(v,(dict,list)) else v for k,v in r.items()})
        os.replace(tmp,out/"individual.csv")
    finally:
        Path(tmp).unlink(missing_ok=True)


def configure():
    a = argparse.ArgumentParser()
    a.add_argument("out",type=Path)
    a.add_argument("--consolidate",action="store_true")
    a.add_argument("--stage",type=int,choices=[1,2],default=1)
    a.add_argument("--scope",choices=["pilot","grid"],default="pilot")
    a.add_argument("--instances",nargs="+")
    a.add_argument("--methods",choices=METHODS,nargs="+")
    a.add_argument("--starts",type=int,nargs="+")
    a.add_argument("--reps",type=int)
    a.add_argument("--seed",type=int,default=20261126)
    a.add_argument("--work",type=int,default=250000)
    a.add_argument("--seconds",type=float,default=5.)
    a.add_argument("--budgets",choices=["work","cpu"],nargs="+",default=["work","cpu"])
    a.add_argument("--workers",type=int,default=1)
    a.add_argument("--index",type=int)
    return a.parse_args()


def main():
    args = configure()
    out = args.out.resolve()
    if args.consolidate:
        consolidate(out)
        return
    cfg = manifest(args)
    if len(set(cfg["budgets"])) != len(cfg["budgets"]):
        raise ValueError("Duplicate budgets")
    cfg["git"] = subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()
    out.mkdir(parents=True,exist_ok=True)
    # Publish a fully written manifest exclusively; concurrent array tasks must agree.
    path = out/"manifest.json"
    with tempfile.NamedTemporaryFile(dir=out,delete=False) as f:
        tmp = Path(f.name)
        f.write(json.dumps(cfg,indent=2).encode())
    try:
        os.link(tmp,path)
    except FileExistsError:
        if json.loads(path.read_text()) != cfg:
            raise ValueError("Different experiment in output directory")
    finally:
        tmp.unlink()
    names = list(cfg["instances"])
    if args.index is not None:
        if not 0 <= args.index < len(names):
            raise ValueError("Array index out of range")
        run_instance(names[args.index],cfg,out)
    else:
        with ProcessPoolExecutor(args.workers) as pool:
            for name in pool.map(partial(run_instance,cfg=cfg,out=out),names):
                print(name,flush=True)
        consolidate(out)


if __name__ == "__main__":
    main()
