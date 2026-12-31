#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
if [ ! -f .env ]; then python scripts/configure.py; fi
python scripts/fetch.py card
python -m ml.training.data card
if [[ ! -e artifacts/metrics.json || ${RETRAIN:-0} == 1 ]]; then
    python -m ml.training.train
fi
python -m scripts.samples
