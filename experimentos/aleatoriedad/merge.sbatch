#!/bin/bash
#SBATCH --job-name=scrp-merge
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=01:00:00
set -euo pipefail
exec "${PYTHON:-python3}" experimentos/aleatoriedad/run.py "$1" --consolidate
