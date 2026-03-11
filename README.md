# Sentiment Intelligence Platform

Vietnamese product sentiment analysis platform using YouTube data, hybrid NLP (Gemini + PhoBERT), and BigQuery analytics.

## Thesis: 12-Week Plan
- Phase 1 (Week 1-3): Data Ingestion — YouTube Crawler + Airflow + GCS
- Phase 2 (Week 4-5): Data Transformation — dbt + BigQuery
- Phase 3 (Week 6-8): NLP Pipeline — Gemini entity extraction + PhoBERT sentiment
- Phase 4 (Week 9-10): Analytics — Bayesian Ranking + Correlation Attribution
- Phase 5 (Week 11-12): Application — FastAPI + Streamlit Dashboard

## Quick Start

### 1. Environment Setup
```bash
cp .env.example .env
# Fill in: YOUTUBE_API_KEY, GCP_PROJECT_ID, GCS_BUCKET_NAME, GEMINI_API_KEY
# Place GCP service account JSON at path specified in GOOGLE_APPLICATION_CREDENTIALS
```

### 2. Start Airflow
```bash
docker compose run --rm airflow-init
docker compose up -d airflow-webserver airflow-scheduler postgres redis
# Open http://localhost:8080 (admin/admin)
```

### 3. Crawl Historical Data (Week 1 — Run Once)
```bash
pip install -r airflow/requirements.txt
python airflow/scripts/crawl_historical.py --months 3
```

### 4. dbt Setup (Week 4)
```bash
cd dbt_transform
pip install dbt-bigquery
dbt deps
dbt run
dbt test
```

### 5. Start Backend API (Week 11)
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## Architecture
```
YouTube API
    ↓
Airflow DAG (youtube_daily_extraction) → GCS raw/youtube/YYYY/MM/DD/
    ↓
BigQuery External Table → dbt staging → intermediate → marts
    ↓
Airflow DAG (sentiment_analysis) → Gemini + PhoBERT → int_sentiment_results
    ↓
dbt marts → agg_daily_product_ranking + causal_events
    ↓
FastAPI → Streamlit Dashboard
```

## Using Claude Code CLI
```bash
# Install Claude Code
npm install -g @anthropic-ai/claude-code

# Run from project root (CLAUDE.md is auto-loaded)
claude

# Or target a specific component
claude --context airflow/plugins/processors/sentiment_analyzer.py
```
