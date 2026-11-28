mkdir -p ~/piloto_aleatoriedad/shim && cd ~/piloto_aleatoriedad
cat > reinicios.py <<'PYEOF'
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
PYEOF
cat > tarea_r.sh <<'EOF'
#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
# Una tarea: corre K instancias seguidas con reinicios.py --index.
set -uo pipefail
B=$HOME/piloto_aleatoriedad; PYTHON=${PYTHON:-$(command -v python3.12)}
command -v git >/dev/null 2>&1 || export PATH="$B/shim:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
K=$1; cd "$2" || exit 1; out=$3
ini=$((SLURM_ARRAY_TASK_ID * K)); mal=0
for i in $(seq $ini $((ini + K - 1))); do
  [ "$i" -lt 480 ] || break
  "$PYTHON" experimentos/aleatoriedad/reinicios.py "$out" --index "$i" || { echo "FALLO indice $i en $(hostname)"; mal=1; }
done
exit $mal
EOF
cat > cerrar_r.sh <<'EOF'
#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
# Cierre: repara instancias incompletas (hasta 40, hasta 5 h) y consolida.
set -uo pipefail
B=$HOME/piloto_aleatoriedad; PYTHON=${PYTHON:-$(command -v python3.12)}
command -v git >/dev/null 2>&1 || export PATH="$B/shim:$PATH"
cd "$1" || exit 1; out=$2
falt=$("$PYTHON" - "$out" <<'PY2'
import json, sqlite3, sys
from pathlib import Path
sys.path.insert(0, 'experimentos/aleatoriedad')
out = Path(sys.argv[1]); mf = out / 'manifest.json'
if not mf.exists():
    print(*range(480)); sys.exit()
from reinicios import specs
cfg = json.loads(mf.read_text()); esp = {json.dumps(s) for s in specs(cfg)}
for i, n in enumerate(cfg['instances']):
    p = out / (n + '.sqlite'); ok = False
    if p.exists():
        try:
            with sqlite3.connect(p) as db: ok = {x[0] for x in db.execute('SELECT id FROM runs')} == esp
        except Exception: ok = False
    if not ok: print(i)
PY2
)
n=$(echo $falt | wc -w); echo "instancias incompletas al cerrar: $n"
if [ "$n" -le 40 ]; then
  for i in $falt; do [ $SECONDS -lt 18000 ] || break; "$PYTHON" experimentos/aleatoriedad/reinicios.py "$out" --index "$i" || echo "FALLO reparando $i"; done
fi
"$PYTHON" experimentos/aleatoriedad/reinicios.py "$out" --consolidate && echo "CONSOLIDADO $out"
EOF
cat > empaquetar_r.py <<'EOF'
# Verifica los dos experimentos de reinicios y arma un paquete liviano para bajar.
import csv, gzip, hashlib, json, sys, tarfile
from pathlib import Path
csv.field_size_limit(10**9)
B = Path.home() / 'piloto_aleatoriedad'; lin, fs = [], []
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
for d in ['reinicios_cal', 'reinicios_val']:
    o = B / d; src = o / 'individual.csv'
    if not src.exists():
        lin.append(f'{d}: INCOMPLETO ({len(list(o.glob("*.sqlite")))} instancias con datos). Volver a ejecutar: bash ~/piloto_aleatoriedad/reinicios.sh'); continue
    cfg = json.loads((o / 'manifest.json').read_text())
    esp = len(cfg['instances']) * len(cfg['budgets']) * len(cfg['restarts']) * cfg['reps']
    dst = o / 'reinicios_ligero.csv.gz'; n = fact = 0; claves = set(); inst = set()
    with open(src, newline='') as fi, gzip.open(dst, 'wt', newline='') as fo:
        r = csv.DictReader(fi); w = csv.DictWriter(fo, fieldnames=r.fieldnames); w.writeheader()
        for x in r:
            w.writerow(x); n += 1; fact += x['feasible'] == '1'; inst.add(x['instance']); claves.add((x['instance'], x['budget'], x['R'], x['rep']))
    ok = n == esp and len(claves) == n and len(inst) == len(cfg['instances'])
    lin.append(f"{d}: {'OK' if ok else 'REVISAR'} filas={n} esperadas={esp} instancias={len(inst)} duplicadas={n - len(claves)} factibles={fact} sha256_original={sha(src)} sha256_ligero={sha(dst)}")
    fs += [dst, o / 'manifest.json'] + sorted(o.glob('host-*.json'))
for nombre in ['etapa2_grilla/etapa2_grilla_ligero.csv.gz', 'val_grilla/val_grilla_ligero.csv.gz']:
    if (B / nombre).exists(): fs.append(B / nombre)
res = B / 'resumen_reinicios.txt'; res.write_text('\n'.join(lin) + '\n')
with tarfile.open(B / 'resultados_reinicios.tar.gz', 'w:gz') as t:
    t.add(res, 'resumen_reinicios.txt')
    for f in fs: t.add(f, str(f.relative_to(B)))
lin.append(f"resultados_reinicios.tar.gz: {(B / 'resultados_reinicios.tar.gz').stat().st_size / 1048576:.1f} MB"); res.write_text('\n'.join(lin) + '\n'); print('\n'.join(lin))
EOF
cat > reinicios.sh <<'EOF'
#!/bin/bash
# Campana de reinicios de la mejora. Protocolo: docs/PROTOCOLO_REINICIOS.md (GitHub).
# Se puede volver a ejecutar: cancela lo que quede en cola de esta campana y relanza solo lo incompleto.
set -uo pipefail
B=$HOME/piloto_aleatoriedad; COD=$B/codigo; VAL=$B/codigo_val; K=${K:-4}
COMMIT=f42429b11e309bcd943ed5e73214db21997ae97e; SHA=58ad4fa155df6e5fadb6821d9f7053d4819b3c767615b5917a1624f284ba168a
export PYTHON=$(command -v python3.12)
[ -n "$PYTHON" ] || { echo "No encuentro python3.12"; exit 1; }
[ "$(sha256sum "$B/reinicios.py" | cut -c1-64)" = "$SHA" ] || { echo "reinicios.py no coincide con la version revisada"; exit 1; }
for d in "$COD" "$VAL"; do
  [ "$(git -C "$d" rev-parse HEAD)" = "$COMMIT" ] || { echo "El codigo de $d no esta en el commit $COMMIT"; exit 1; }
  git -C "$d" diff --quiet HEAD -- experimentos src || { echo "El codigo de $d tiene cambios locales en experimentos/ o src/"; exit 1; }
  cp "$B/reinicios.py" "$d/experimentos/aleatoriedad/reinicios.py"
done
[ "$(ls $VAL/instancias/c_n_*_i_1[0-9].txt 2>/dev/null | wc -l)" -eq 480 ] || { echo "Faltan las 480 instancias de validacion en $VAL"; exit 1; }
printf '\043\041/bin/bash\necho %s\n' "$COMMIT" > "$B/shim/git"; chmod +x "$B/shim/git" "$B"/*.sh
NOMBRES="reinicios_cal,reinicios_val,cierre-reinicios_cal,cierre-reinicios_val,empaquetar_r"
if squeue -h -u "$USER" --name="$NOMBRES" -o %i | grep -q .; then
  echo "Cancelo los trabajos anteriores de esta campana (lo ya calculado se conserva)"; scancel -u "$USER" --name="$NOMBRES"; sleep 20
fi
SB="sbatch --parsable --partition=main --exclude=mn004"; CIERRES=""; : > "$B/jobs_reinicios.tsv"
lanzar () {
  local nombre=$1 dir=$2 a c nt=$(( (480 + K - 1) / K - 1 )); local out=$B/$nombre
  [ -f "$out/individual.csv" ] && { echo "$nombre: ya completo"; return; }
  mkdir -p "$out/logs"
  a=$($SB --job-name="$nombre" --time=04:00:00 --array=0-$nt --output="$out/logs/tarea-%A-%a.out" "$B/tarea_r.sh" "$K" "$dir" "$out") || { echo "$nombre: ERROR al enviar el arreglo"; return; }
  a=${a%%;*}
  c=$($SB --job-name="cierre-$nombre" --dependency=afterany:$a --time=06:00:00 --output="$out/logs/cierre-%j.out" "$B/cerrar_r.sh" "$dir" "$out") || { echo "$nombre: ERROR al enviar el cierre"; return; }
  c=${c%%;*}; CIERRES="$CIERRES:$c"
  printf '%s\t%s\t%s\n' "$nombre" "$a" "$c" >> "$B/jobs_reinicios.tsv"; echo "$nombre: arreglo $a ($((nt + 1)) tareas), cierre $c"
}
lanzar reinicios_cal "$COD"
lanzar reinicios_val "$VAL"
DEP=""; [ -n "$CIERRES" ] && DEP="--dependency=afterany$CIERRES"
P=$($SB --job-name=empaquetar_r --mem=4G --time=01:00:00 --output="$B/empaquetar_r-%j.out" $DEP --wrap "$PYTHON $B/empaquetar_r.py") && echo "empaquetar_r: ${P%%;*}"
echo "Trabajos en cola: $(squeue -h -u "$USER" -r -o %i | wc -l)"
EOF
bash reinicios.sh
