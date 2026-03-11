#!/bin/bash
set -e

echo "=== Sentiment Intelligence Platform Setup ==="

if [ ! -f .env ]; then
    cp .env.example .env
    echo "[1/5] Created .env from .env.example — please fill in your credentials"
    echo "      Required: YOUTUBE_API_KEY, GCP_PROJECT_ID, GCS_BUCKET_NAME, GEMINI_API_KEY"
    echo "      Place your GCP service account JSON at: airflow/configs/"
    exit 1
fi

echo "[2/5] Initializing Airflow database..."
docker compose run --rm airflow-init

echo "[3/5] Starting core services..."
docker compose up -d postgres redis airflow-webserver airflow-scheduler

echo "[4/5] Waiting for Airflow to be healthy..."
until curl -sf http://localhost:8080/health > /dev/null; do
    printf '.'
    sleep 3
done
echo ""

echo "[5/5] Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Open Airflow UI: http://localhost:8080 (admin/admin)"
echo "  2. Crawl historical data: python airflow/scripts/crawl_historical.py --months 3"
echo "  3. Enable DAG: youtube_daily_extraction in the Airflow UI"
