from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from core.config import load_tenant_config, AppConfig
from loaders.bigquery_loader import BigQueryLoader
from processors.entity_extractor import EntityExtractor
from processors.language_router import LanguageRouter
from processors.sentiment_analyzer import (
    ConfidenceRoutingAnalyzer,
    GeminiFallbackAnalyzer,
    PhoBERTSentimentAnalyzer,
)

_TENANT_CONFIG_PATH = "/opt/airflow/tenant_configs/demo_tenant.yaml"
_PHOBERT_MODEL_PATH = "/opt/airflow/models/phobert-sentiment"
_BATCH_SIZE = 100

default_args = {
    "owner": "sentiment-platform",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=15),
    "email_on_failure": False,
}


def fetch_unprocessed_sentences(**context) -> None:
    app_config = AppConfig.from_env()
    bq = BigQueryLoader(app_config.gcp_project_id, app_config.bigquery_dataset)
    run_date = context["ds"]
    sql = f"""
        SELECT sentence_id, video_id, sentence_text
        FROM `{app_config.bigquery_dataset}.int_comment_sentences`
        WHERE DATE(processed_date) = '{run_date}'
          AND sentiment_label IS NULL
        LIMIT 10000
    """
    rows = bq.run_query(sql)
    context["ti"].xcom_push(key="sentences", value=rows)


def run_nlp_pipeline(**context) -> None:
    app_config = AppConfig.from_env()
    config = load_tenant_config(_TENANT_CONFIG_PATH)
    sentences = context["ti"].xcom_pull(key="sentences", task_ids="fetch_unprocessed_sentences")

    entity_extractor = EntityExtractor(api_key=app_config.gemini_api_key)
    language_router = LanguageRouter()
    phobert = PhoBERTSentimentAnalyzer(model_path=_PHOBERT_MODEL_PATH)
    phobert.load()
    gemini_fallback = GeminiFallbackAnalyzer(api_key=app_config.gemini_api_key)
    router = ConfidenceRoutingAnalyzer(phobert, gemini_fallback)

    results = []
    texts = [row["sentence_text"] for row in sentences]
    entity_results = entity_extractor.extract_batch(texts)

    for row, entity_data in zip(sentences, entity_results):
        text = row["sentence_text"]
        segment = entity_data.get("segment", text)
        sentiment = router.analyze(segment)
        results.append({
            "sentence_id": row["sentence_id"],
            "video_id": row["video_id"],
            "entity": entity_data.get("entity", "unknown"),
            "aspect_l1": entity_data.get("aspect_l1", "unknown"),
            "segment": segment,
            "sentiment_label": sentiment.label,
            "sentiment_score": sentiment.score,
            "confidence_score": sentiment.confidence,
            "inference_model": sentiment.inference_model,
            "processed_at": datetime.utcnow().isoformat(),
        })

    context["ti"].xcom_push(key="nlp_results", value=results)


def save_results(**context) -> None:
    app_config = AppConfig.from_env()
    results = context["ti"].xcom_pull(key="nlp_results", task_ids="run_nlp_pipeline")
    bq = BigQueryLoader(app_config.gcp_project_id, app_config.bigquery_dataset)
    bq.upload_batch(results, table_id="int_sentiment_results")
    phobert_count = sum(1 for r in results if r["inference_model"] == "phobert")
    gemini_count = len(results) - phobert_count
    print(f"Saved {len(results)} results | PhoBERT: {phobert_count} | Gemini: {gemini_count}")


with DAG(
    dag_id="sentiment_analysis",
    default_args=default_args,
    description="NLP pipeline: entity extraction + sentiment scoring",
    schedule="0 4 * * *",
    start_date=datetime(2026, 3, 1),
    catchup=False,
    tags=["nlp", "sentiment", "phase3"],
) as dag:

    task_fetch = PythonOperator(
        task_id="fetch_unprocessed_sentences",
        python_callable=fetch_unprocessed_sentences,
    )

    task_nlp = PythonOperator(
        task_id="run_nlp_pipeline",
        python_callable=run_nlp_pipeline,
    )

    task_save = PythonOperator(
        task_id="save_results",
        python_callable=save_results,
    )

    task_fetch >> task_nlp >> task_save
