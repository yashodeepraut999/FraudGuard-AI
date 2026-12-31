FROM node:22-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim-bookworm AS dependencies
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MPLCONFIGDIR=/tmp/mpl
COPY backend/requirements.lock .
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir -r requirements.lock
FROM scratch AS source
COPY backend/app backend/app
COPY ml ml
COPY scripts scripts
COPY streaming streaming
COPY --from=ui /ui/dist frontend/dist
FROM dependencies AS runtime
COPY --from=source / /app/
EXPOSE 3000
CMD ["uvicorn","backend.app.main:app","--host","0.0.0.0","--port","3000","--no-access-log"]
