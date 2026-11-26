#!/bin/bash
#SBATCH --job-name=scrp-constr
#SBATCH --cpus-per-task=1
#SBATCH --ntasks=1
#SBATCH --mem=2G
#SBATCH --time=02:00:00
set -euo pipefail
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
exec "${PYTHON:-python3}" experimentos/aleatoriedad/run.py "$@" --index "${SLURM_ARRAY_TASK_ID:?}"
