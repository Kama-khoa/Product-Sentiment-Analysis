from typing import List, Dict, Any
from google.cloud import bigquery
from core.base_loader import BaseLoader
import logging

logger = logging.getLogger(__name__)


class BigQueryLoader(BaseLoader):

    def __init__(self, project_id: str, dataset_id: str):
        super().__init__(project_id)
        self._dataset_id = dataset_id
        self._client = bigquery.Client(project=project_id)

    def upload(self, data: List[Any], destination: str) -> bool:
        return self.insert_rows(data, destination)

    def insert_rows(self, rows: List[Dict], table_id: str) -> bool:
        table_ref = f"{self.project_id}.{self._dataset_id}.{table_id}"
        try:
            errors = self._client.insert_rows_json(table_ref, rows)
            if errors:
                logger.error(f"[BQ] insert_rows({table_id}) errors: {errors}")
                return False
            logger.info(f"[BQ] Inserted {len(rows)} rows → {table_ref}")
            return True
        except Exception as e:
            logger.error(f"[BQ] insert_rows({table_id}) failed: {e}")
            return False

    def run_query(self, sql: str) -> List[Dict]:
        try:
            job = self._client.query(sql)
            return [dict(row) for row in job.result()]
        except Exception as e:
            logger.error(f"[BQ] run_query() failed: {e}\nSQL: {sql[:200]}")
            return []

    def log_run(
        self, tenant_id: str, run_date: str, status: str, records_processed: int
    ) -> bool:
        row = {
            "tenant_id": tenant_id,
            "run_date": run_date,
            "status": status,
            "records_processed": records_processed,
        }
        return self.insert_rows([row], "pipeline_run_logs")
