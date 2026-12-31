# Source after scripts/configure.py to use Compose infrastructure from the host.
set -a
. ./.env
set +a
export DATABASE_URL="postgresql+psycopg://guard:$POSTGRES_PASSWORD@127.0.0.1:55432/guard"
export REDIS_URL=redis://127.0.0.1:56379
export KAFKA_BOOTSTRAP=localhost:59092
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
