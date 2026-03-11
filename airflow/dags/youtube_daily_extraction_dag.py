from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from core.config import load_tenant_config, get_all_keywords, AppConfig
from extractors.youtube_extractor import YouTubeExtractor
from loaders.gcs_loader import GCSLoader
from utils.date_helpers import get_yesterday

_TENANT_CONFIG_PATH = "/opt/airflow/tenant_configs/demo_tenant.yaml"

default_args = {
    "owner": "sentiment-platform",
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=10),
    "email_on_failure": False,
}


def extract_and_upload(**context) -> None:
    config = load_tenant_config(_TENANT_CONFIG_PATH)
    app_config = AppConfig.from_env()
    extractor = YouTubeExtractor(config)
    loader = GCSLoader(app_config.gcs_bucket)
    start_date, end_date = get_yesterday()
    keywords = get_all_keywords(config)

    results_summary = []
    for keyword in keywords:
        result = extractor.extract(keyword, start_date, end_date)
        gcs_path = loader.upload(result)
        results_summary.append({
            "keyword": keyword,
            "video_count": result["video_count"],
            "comment_count": result["comment_count"],
            "gcs_path": gcs_path,
        })

    context["ti"].xcom_push(key="results_summary", value=results_summary)


def log_metadata(**context) -> None:
    summary = context["ti"].xcom_pull(key="results_summary", task_ids="extract_and_upload")
    total_videos = sum(r["video_count"] for r in summary)
    total_comments = sum(r["comment_count"] for r in summary)
    print(f"Date: {context['ds']} | Videos: {total_videos} | Comments: {total_comments}")
    for r in summary:
        print(f"  [{r['keyword']}] {r['video_count']} videos → {r['gcs_path']}")


with DAG(
    dag_id="youtube_daily_extraction",
    default_args=default_args,
    description="Daily YouTube extraction to GCS",
    schedule="0 2 * * *",
    start_date=datetime(2026, 3, 1),
    catchup=False,
    tags=["ingestion", "youtube", "phase1"],
) as dag:

    task_extract = PythonOperator(
        task_id="extract_and_upload",
        python_callable=extract_and_upload,
    )

    task_log = PythonOperator(
        task_id="log_metadata",
        python_callable=log_metadata,
    )

    task_extract >> task_log
