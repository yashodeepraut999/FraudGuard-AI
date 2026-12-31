#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
if [[ ! -f data/samples/replay.json || ! -e artifacts/metrics.json ]]; then bash scripts/prepare.sh; fi
if [[ ! -f frontend/dist/index.html ]]; then
  (cd frontend && npm ci && npm run build)
fi
python -m scripts.seed
exec python -m uvicorn backend.app.main:app --port "${HTTP_PORT:-3000}" --no-access-log
