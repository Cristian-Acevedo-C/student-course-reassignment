#!/bin/bash
# Submit from repository root on shared storage. All arguments after OUT go to run.py.
set -euo pipefail
out="${1:?usage: submit.sh OUT [runner options]}"
shift
src=experimentos/aleatoriedad
py="${PYTHON:-python3}"
count="$("$py" "$src/array_count.py" "$out" "$@")"
mkdir -p "$out/logs"
flags=(--parsable --output="$out/logs/%x-%A-%a.out")
[[ -z "${PARTITION:-}" ]] || flags+=(--partition="$PARTITION")
[[ -z "${ACCOUNT:-}" ]] || flags+=(--account="$ACCOUNT")
extra=()
[[ -z "${WALLTIME:-}" ]] || extra+=(--time="$WALLTIME")
job="$(sbatch "${flags[@]}" "${extra[@]}" --array="0-$((count-1))%${CONCURRENCY:-4}" "$src/array.sbatch" "$out" "$@")"
sbatch "${flags[@]}" --dependency="afterok:${job%%;*}" "$src/merge.sbatch" "$out"
