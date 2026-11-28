#!/usr/bin/env bash
# Comandos con que se corrió esta grilla en Leftraru (NLHPC) el 27-11-2026, desde la raíz del repo
# en la rama exp/constructivo-aleatoriedad-20261126 (commit f42429b).
# El nodo mn004 no tiene git y el motor lo llama al arrancar: hay que excluirlo.
set -euo pipefail
export PYTHON=$(command -v python3.12)
OUT=${OUT:-$HOME/piloto_aleatoriedad/grilla_D_F3_K3_cursos}
mkdir -p "$OUT/logs"
A=$(sbatch --parsable --partition=main --exclude=mn004 --output="$OUT/logs/%x-%A-%a.out" --array=0-479%100 \
    experimentos/aleatoriedad/array.sbatch "$OUT" --scope grid --stage 1 --methods D F3 K3 courses --reps 100)
M=$(sbatch --parsable --partition=main --exclude=mn004 --output="$OUT/logs/%x-%A.out" --dependency=afterok:${A%%;*} \
    experimentos/aleatoriedad/merge.sbatch "$OUT")
echo "Array: $A  Consolidación: $M  ->  $OUT/individual.csv (144.481 líneas)"
