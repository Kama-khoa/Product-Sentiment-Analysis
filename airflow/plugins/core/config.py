import os
import yaml
from dataclasses import dataclass
from typing import List


@dataclass
class TenantConfig:
    tenant_id: str
    keywords: List[str]
    platform: str
    max_results: int
    language: str

    @classmethod
    def from_yaml(cls, path: str) -> "TenantConfig":
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return cls(
            tenant_id=data["tenant_id"],
            keywords=data["keywords"],
            platform=data.get("platform", "youtube"),
            max_results=data.get("max_results", 100),
            language=data.get("language", "vi"),
        )


@dataclass
class AppConfig:
    gcp_project_id: str
    gcs_bucket: str
    bigquery_dataset: str
    bigquery_location: str
    google_application_credentials: str
    youtube_api_key: str
    gemini_api_key: str
    redis_host: str
    redis_port: int
    api_secret_key: str

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            gcp_project_id=os.environ["GCP_PROJECT_ID"],
            gcs_bucket=os.environ["GCS_BUCKET_NAME"],
            bigquery_dataset=os.environ["BIGQUERY_DATASET"],
            bigquery_location=os.environ.get("BIGQUERY_LOCATION", "asia-southeast1"),
            google_application_credentials=os.environ["GOOGLE_APPLICATION_CREDENTIALS"],
            youtube_api_key=os.environ["YOUTUBE_API_KEY"],
            gemini_api_key=os.environ["GEMINI_API_KEY"],
            redis_host=os.environ.get("REDIS_HOST", "localhost"),
            redis_port=int(os.environ.get("REDIS_PORT", 6379)),
            api_secret_key=os.environ.get("API_SECRET_KEY", "dev-key-change-in-production"),
        )


def load_tenant_config(path: str) -> TenantConfig:
    return TenantConfig.from_yaml(path)


def get_all_keywords(config: TenantConfig) -> List[str]:
    return config.keywords
