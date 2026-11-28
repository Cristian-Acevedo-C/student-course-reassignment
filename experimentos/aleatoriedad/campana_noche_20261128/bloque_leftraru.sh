mkdir -p ~/piloto_aleatoriedad/shim && cd ~/piloto_aleatoriedad
cat > tarea.sh <<'EOF'
#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
# Una tarea del arreglo: corre K instancias seguidas con el motor (run.py --index).
set -uo pipefail
B=$HOME/piloto_aleatoriedad; PYTHON=${PYTHON:-$(command -v python3.12)}
command -v git >/dev/null 2>&1 || export PATH="$B/shim:$PATH"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
K=$1; cd "$2" || exit 1; out=$3; shift 3
ini=$((SLURM_ARRAY_TASK_ID * K)); mal=0
for i in $(seq $ini $((ini + K - 1))); do
  [ "$i" -lt 480 ] || break
  "$PYTHON" experimentos/aleatoriedad/run.py "$out" "$@" --index "$i" || { echo "FALLO indice $i en $(hostname)"; mal=1; }
done
exit $mal
EOF
cat > cerrar.sh <<'EOF'
#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=16G
# Cierre de un experimento: repara las instancias incompletas (hasta 60, hasta 4 h) y consolida.
set -uo pipefail
B=$HOME/piloto_aleatoriedad; PYTHON=${PYTHON:-$(command -v python3.12)}
command -v git >/dev/null 2>&1 || export PATH="$B/shim:$PATH"
cd "$1" || exit 1; out=$2; shift 2
falt=$("$PYTHON" "$B/faltantes.py" "$out"); n=$(echo $falt | wc -w)
echo "instancias incompletas al cerrar: $n"
if [ "$n" -le 60 ]; then
  for i in $falt; do
    [ $SECONDS -lt 14400 ] || break
    "$PYTHON" experimentos/aleatoriedad/run.py "$out" "$@" --index "$i" || echo "FALLO reparando indice $i"
  done
fi
"$PYTHON" experimentos/aleatoriedad/run.py "$out" --consolidate && echo "CONSOLIDADO $out"
EOF
cat > faltantes.py <<'EOF'
# Imprime los indices de las instancias cuyo archivo de resultados no esta completo.
import json, sqlite3, sys
from pathlib import Path
sys.path.insert(0, 'experimentos/aleatoriedad')
out = Path(sys.argv[1]); mf = out / 'manifest.json'
if not mf.exists():
    print(*range(480)); sys.exit()
from run import specs
cfg = json.loads(mf.read_text()); esperadas = {json.dumps(s) for s in specs(cfg)}
for i, nombre in enumerate(cfg['instances']):
    p = out / (nombre + '.sqlite'); ok = False
    if p.exists():
        try:
            with sqlite3.connect(p) as db: ok = {x[0] for x in db.execute('SELECT id FROM runs')} == esperadas
        except Exception: ok = False
    if not ok: print(i)
EOF
cat > generar_val.sh <<'EOF'
#!/bin/bash
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
# Conjunto de validacion: 480 instancias nuevas (replicas 10 a 19) con el mismo generador.
set -uo pipefail
PYTHON=${PYTHON:-$(command -v python3.12)}
cd "$HOME/piloto_aleatoriedad/codigo_val" || exit 1
[ "$(ls instancias/c_n_*_i_1[0-9].txt 2>/dev/null | wc -l)" -eq 480 ] && { echo "ya generadas"; exit 0; }
rm -f instancias/c_n_*.txt testigos/testigo_c_n_*.txt
for n in 9 18 27 36; do for l in 3 5 7; do for s in 4 5 6 7; do for i in $(seq 10 19); do
  "$PYTHON" src/generar_instancias.py --caso $n $l $s $i --destino instancias --testigos testigos >/dev/null || exit 1
done; done; done; done
[ "$(ls instancias/c_n_*.txt | wc -l)" -eq 480 ] && echo "480 instancias de validacion generadas"
EOF
cat > empaquetar.py <<'EOF'
# Verifica cada experimento y arma los paquetes livianos para bajar. Los originales quedan intactos.
import collections, csv, gzip, hashlib, json, os, subprocess, sys, tarfile
from pathlib import Path
csv.field_size_limit(10**9)
sys.path.insert(0, 'experimentos/aleatoriedad')
from run import specs
B = Path.home() / 'piloto_aleatoriedad'
EXPS = ['etapa2_cpu', 'etapa2_grilla', 'val_cpu', 'val_grilla', 'etapa2_otros', 'etapa2_presup_50k', 'etapa2_presup_1M', 'etapa2_cpu_15s', 'etapa1_8metodos']
QUITAR = {'assignment', 'entry_assignment', 'construction_seeds'}   # las semillas se reconstruyen con el manifiesto
TIEMPOS = {'construction_cpu', 'construction_wall', 'cpu_total', 'wall_total', 'improvement_cpu', 'improvement_wall', 'overrun_cpu'}
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
lin, grupos = [], {'etapa2': [], 'etapa1': []}
for d in EXPS:
    o = B / d; src = o / 'individual.csv'; mf = o / 'manifest.json'
    if not src.exists():
        n = len(list(o.glob('*.sqlite'))) if o.exists() else 0
        lin.append(f'{d}: INCOMPLETO ({n} instancias con datos). Volver a ejecutar: bash ~/piloto_aleatoriedad/noche.sh'); continue
    cfg = json.loads(mf.read_text()); esp = len(cfg['instances']) * sum(1 for _ in specs(cfg))
    dst = o / (d + '_ligero.csv.gz'); n = fact = 0; inst = set(); claves = set()
    with open(src, newline='') as fi, gzip.open(dst, 'wt', newline='') as fo:
        r = csv.DictReader(fi); k = [c for c in r.fieldnames if c not in QUITAR]
        w = csv.DictWriter(fo, fieldnames=k, extrasaction='ignore'); w.writeheader()
        for x in r:
            for t in TIEMPOS:
                if x.get(t): x[t] = f'{float(x[t]):.6f}'
            w.writerow(x); n += 1; inst.add(x['instance']); fact += x['feasible'] == '1'
            claves.add((x['instance'], x['method'], x['rep'], x['A'], x['budget']))
    ok = n == esp and len(claves) == n and len(inst) == len(cfg['instances'])
    lin.append(f"{d}: {'OK' if ok else 'REVISAR'} filas={n} esperadas={esp} instancias={len(inst)} duplicadas={n - len(claves)} factibles={fact} sha256_original={sha(src)} sha256_ligero={sha(dst)}")
    grupos['etapa1' if cfg['stage'] == 1 else 'etapa2'] += [dst, mf] + sorted(o.glob('host-*.json'))
try:
    s = subprocess.run(['sacct', '-u', os.environ.get('USER', ''), '-S', 'now-2days', '-n', '-X', '-P', '--format=JobName,State'], capture_output=True, text=True, timeout=300).stdout
    c = collections.Counter(tuple(l.split('|')[:2]) for l in s.splitlines() if l.strip())
    lin += ['', 'Estados de SLURM (trabajo, estado, cantidad):'] + [f'{a}\t{b}\t{v}' for (a, b), v in sorted(c.items())]
except Exception as e:
    lin.append(f'(sin resumen de sacct: {e})')
res = B / 'resumen_noche.txt'; res.write_text('\n'.join(lin) + '\n')
for g, fs in grupos.items():
    if not fs: continue
    tp = B / f'resultados_noche_{g}.tar.gz'
    with tarfile.open(tp, 'w:gz') as t:
        t.add(res, 'resumen_noche.txt')
        if (B / 'jobs.tsv').exists(): t.add(B / 'jobs.tsv', 'jobs.tsv')
        for f in fs: t.add(f, str(Path(f).relative_to(B)))
    lin.append(f'{tp.name}: {tp.stat().st_size / 1048576:.1f} MB')
res.write_text('\n'.join(lin) + '\n'); print('\n'.join(lin))
EOF
cat > noche.sh <<'EOF'
#!/bin/bash
# Campana nocturna del 28-11-2026. Protocolo: docs/PROTOCOLO_ETAPA2.md (GitHub).
# Se puede volver a ejecutar: cancela lo que quede en cola de esta campana y relanza solo lo incompleto.
set -uo pipefail
B=$HOME/piloto_aleatoriedad; COD=$B/codigo; VAL=$B/codigo_val; K=${K:-5}
COMMIT=f42429b11e309bcd943ed5e73214db21997ae97e
export PYTHON=$(command -v python3.12)
[ -n "$PYTHON" ] || { echo "No encuentro python3.12"; exit 1; }
[ "$(git -C "$COD" rev-parse HEAD)" = "$COMMIT" ] || { echo "El codigo de $COD no esta en el commit $COMMIT"; exit 1; }
[ -z "$(git -C "$COD" status --porcelain --untracked-files=no)" ] || { echo "El codigo de $COD tiene cambios locales"; exit 1; }
printf '\043\041/bin/bash\necho %s\n' "$COMMIT" > "$B/shim/git"; chmod +x "$B/shim/git" "$B"/*.sh
EXPS="etapa2_cpu etapa2_grilla val_cpu val_grilla etapa2_otros etapa2_presup_50k etapa2_presup_1M etapa2_cpu_15s etapa1_8metodos"
NOMBRES="scrp-constr,scrp-merge,empaquetar,generar_val"; for e in $EXPS; do NOMBRES="$NOMBRES,$e,merge-$e,cierre-$e"; done
if squeue -h -u "$USER" --name="$NOMBRES" -o %i | grep -q .; then
  echo "Cancelo los trabajos anteriores de esta campana (lo ya calculado se conserva)"; scancel -u "$USER" --name="$NOMBRES"; sleep 20
fi
[ -d "$VAL/.git" ] || git clone -q "$COD" "$VAL" || echo "No pude crear $VAL"
SB="sbatch --parsable --partition=main --exclude=mn004"
: > "$B/jobs.tsv"; CIERRES=""; GEN=""
[ -d "$VAL/.git" ] && GEN=$($SB --job-name=generar_val --time=01:00:00 --output="$B/generar_val-%j.out" "$B/generar_val.sh") && GEN=${GEN%%;*}
echo "generar_val: ${GEN:-NO ENVIADO}"
lanzar () {
  local nombre=$1 dir=$2 dep="" a c nt=$(( (480 + K - 1) / K - 1 )); shift 2
  local out=$B/$nombre
  [ -f "$out/individual.csv" ] && { echo "$nombre: ya completo"; return; }
  if [ "$dir" = "$VAL" ]; then
    [ -n "$GEN" ] || { echo "$nombre: sin instancias de validacion, no se lanza"; return; }
    dep="--dependency=afterok:$GEN --kill-on-invalid-dep=yes"
  fi
  mkdir -p "$out/logs"
  a=$($SB --job-name="$nombre" $dep --time=06:00:00 --array=0-$nt --output="$out/logs/tarea-%A-%a.out" "$B/tarea.sh" "$K" "$dir" "$out" "$@") || { echo "$nombre: ERROR al enviar el arreglo"; return; }
  a=${a%%;*}
  c=$($SB --job-name="cierre-$nombre" --dependency=afterany:$a --time=06:00:00 --output="$out/logs/cierre-%j.out" "$B/cerrar.sh" "$dir" "$out" "$@") || { echo "$nombre: ERROR al enviar el cierre"; return; }
  c=${c%%;*}; CIERRES="$CIERRES:$c"
  printf '%s\t%s\t%s\n' "$nombre" "$a" "$c" >> "$B/jobs.tsv"; echo "$nombre: arreglo $a ($((nt + 1)) tareas), cierre $c"
}
G="--scope grid --stage 2 --reps 5"; AS="--starts 1 2 4 6 10 20 50 100"
lanzar etapa2_cpu        "$COD" $G --methods courses $AS --budgets cpu --seconds 5
lanzar etapa2_grilla     "$COD" $G --methods courses $AS --budgets work --work 250000
lanzar val_cpu           "$VAL" $G --methods courses $AS --budgets cpu --seconds 5
lanzar val_grilla        "$VAL" $G --methods courses $AS --budgets work --work 250000
K=2 lanzar etapa2_otros  "$COD" $G --methods K3 ties both $AS --budgets work --work 250000
lanzar etapa2_presup_50k "$COD" $G --methods courses --starts 1 10 100 --budgets work --work 50000
lanzar etapa2_presup_1M  "$COD" $G --methods courses --starts 1 10 100 --budgets work --work 1000000
lanzar etapa2_cpu_15s    "$COD" $G --methods courses --starts 1 10 100 --budgets cpu --seconds 15
lanzar etapa1_8metodos   "$COD" --scope grid --stage 1 --methods D F2 F3 K2 K3 courses ties both --reps 100
DEP=""; [ -n "$CIERRES" ] && DEP="--dependency=afterany$CIERRES"
P=$($SB --job-name=empaquetar --mem=8G --time=03:00:00 --output="$B/empaquetar-%j.out" $DEP --wrap "cd $COD && $PYTHON $B/empaquetar.py") && echo "empaquetar: ${P%%;*}"
echo "Limite de tiempo de main: $(sinfo -h -p main -o %l | head -1) | trabajos en cola: $(squeue -h -u "$USER" -r -o %i | wc -l)"
EOF
bash noche.sh
