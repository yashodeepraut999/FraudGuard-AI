"""Host preview backed by Compose services. Allow for a cold database on wake."""

import os
import time
from dotenv import load_dotenv
import psycopg
import uvicorn


def main():
    load_dotenv(".env")
    db_url = (
        "postgresql://guard:"
        + os.environ["POSTGRES_PASSWORD"]
        + "@127.0.0.1:55432/guard"
    )
    os.environ.update(
        DATABASE_URL=db_url.replace("postgresql:", "postgresql+psycopg:"),
        REDIS_URL="redis://127.0.0.1:56379",
        KAFKA_BOOTSTRAP="localhost:59092",
        OMP_NUM_THREADS="2",
        OPENBLAS_NUM_THREADS="1",
    )
    for attempt in range(30):
        try:
            with psycopg.connect(db_url, connect_timeout=2):
                break
        except psycopg.OperationalError:
            if attempt == 29:
                raise
            time.sleep(2)
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=3000, access_log=False)


if __name__ == "__main__":
    main()
