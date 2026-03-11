# Sentiment Intelligence Platform — Claude Code Context

## Project Overview
A Vietnamese product sentiment analysis platform that crawls YouTube comments,
runs a hybrid NLP pipeline (Gemini + PhoBERT), and surfaces insights via a
Streamlit dashboard.

## Architecture
```
YouTube API → Airflow (ingestion) → GCS (raw) → BigQuery (via dbt) → NLP Pipeline → Streamlit Dashboard
```

## Monorepo Structure
```
youtube-sentiment-pipeline/
├── airflow/          # Data ingestion pipeline (Phase 1-3)
│   ├── dags/         # Airflow DAG definitions
│   └── plugins/      # Extractors, loaders, processors, utils
├── dbt_transform/    # Data transformation (Phase 2)
├── backend/          # FastAPI REST API (Phase 5)
├── ml_models/        # PhoBERT fine-tune scripts (Phase 3)
├── notebooks/        # EDA and prototyping
└── tenant_configs/   # Per-tenant keyword configurations
```

## Key Technical Decisions
- PhoBERT handles sentiment classification (3-class: POS/NEG/NEU)
- Gemini API handles entity + aspect extraction (world knowledge needed)
- Confidence-Routing: PhoBERT confidence > 0.80 → use result, else → Gemini fallback
- dbt manages all BigQuery transformations (staging → intermediate → marts)
- Streamlit for dashboard (faster than React for thesis timeline)

## Environment Variables
All secrets in `.env` (never commit). See `.env.example` for required keys:
- `YOUTUBE_API_KEY` - YouTube Data API v3
- `GCP_PROJECT_ID` - Google Cloud project
- `GCS_BUCKET_NAME` - Raw data bucket: youtube-sentiment-raw
- `GEMINI_API_KEY` - Gemini API for NLP
- `GOOGLE_APPLICATION_CREDENTIALS` - Path to GCP service account JSON

## Development Commands
```bash
# Start Airflow
docker compose up -d

# Run dbt transformations
cd dbt_transform && dbt run && dbt test

# Start FastAPI backend
cd backend && uvicorn main:app --reload

# Run tests
pytest airflow/plugins/ -v

# Fine-tune PhoBERT (GPU required)
python ml_models/scripts/train_phobert.py

# Crawl historical data (run once, week 1)
python airflow/scripts/crawl_historical.py --months 3
```

## BigQuery Schema
- Dataset: sentiment_platform
- Layers: raw_* → stg_* → int_* → mart_*

## NLP Pipeline Flow
1. int_comment_sentences → clean sentences from BigQuery
2. entity_extractor.py → Gemini extracts entity + aspect + segment
3. sentiment_analyzer.py → PhoBERT scores segment → Gemini fallback if confidence <= 0.80
4. Results saved to int_sentiment_results with inference_model column

## Coding Conventions
- No inline comments in code
- Each class in its own file
- Type hints on all function signatures
- Dataclasses for config objects
- Raise specific exceptions, never bare except:

## Current Phase
Phase 1 — Data Ingestion (Week 1-3)
Next: dbt transformation setup (Week 4-5)
