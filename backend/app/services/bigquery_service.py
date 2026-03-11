import os
from typing import List, Dict, Any, Optional
from google.cloud import bigquery
import logging

logger = logging.getLogger(__name__)


class BigQueryService:

    def __init__(self):
        self._client = bigquery.Client(project=os.environ["GCP_PROJECT_ID"])
        self._dataset = os.environ["BIGQUERY_DATASET"]

    def _query(self, sql: str) -> List[Dict]:
        try:
            job = self._client.query(sql)
            return [dict(row) for row in job.result()]
        except Exception as e:
            logger.error(f"[BigQueryService] Query failed: {e}\nSQL: {sql[:200]}")
            return []

    def get_top_products(
        self, tenant_id: str, date: Optional[str] = None, limit: int = 10
    ) -> List[Dict]:
        date_filter = f"AND ranking_date = '{date}'" if date else ""
        sql = f"""
        SELECT
            daily_rank      AS rank,
            product_name,
            bayesian_score,
            controversy_index,
            controversy_level,
            mention_count,
            ranking_date
        FROM `{self._dataset}.marts.agg_daily_product_ranking`
        WHERE tenant_id = '{tenant_id}'
          {date_filter}
          AND daily_rank <= {limit}
        ORDER BY ranking_date DESC, daily_rank ASC
        LIMIT {limit}
        """
        return self._query(sql)

    def get_product_aspects(
        self, product_name: str, tenant_id: str, date_from: str, date_to: str
    ) -> List[Dict]:
        sql = f"""
        SELECT
            aspect_l1,
            aspect_l2,
            AVG(sentiment_score)   AS sentiment_score,
            MAX(sentiment_label)   AS sentiment_label,
            COUNT(*)               AS mention_count
        FROM `{self._dataset}.marts.fact_product_mentions`
        WHERE product_name = '{product_name}'
          AND tenant_id    = '{tenant_id}'
          AND mention_date BETWEEN '{date_from}' AND '{date_to}'
        GROUP BY aspect_l1, aspect_l2
        ORDER BY mention_count DESC
        """
        return self._query(sql)

    def get_attribution_events(
        self, product_name: str, tenant_id: str
    ) -> List[Dict]:
        sql = f"""
        SELECT
            breakpoint_date,
            sentiment_before,
            sentiment_after,
            sentiment_change,
            event_date,
            event_type,
            event_description,
            event_magnitude,
            attribution_score,
            interpretation,
            source_url,
            explanation
        FROM `{self._dataset}.marts.causal_events`
        WHERE product_name = '{product_name}'
          AND tenant_id    = '{tenant_id}'
        ORDER BY breakpoint_date DESC, attribution_score DESC
        """
        return self._query(sql)

    def get_trend_forecast(
        self, product_name: str, tenant_id: str
    ) -> List[Dict]:
        sql = f"""
        SELECT
            forecast_date,
            predicted_volume,
            lower_bound,
            upper_bound
        FROM `{self._dataset}.marts.forecast_trends`
        WHERE product_name = '{product_name}'
          AND tenant_id    = '{tenant_id}'
          AND forecast_date >= CURRENT_DATE()
        ORDER BY forecast_date ASC
        """
        return self._query(sql)

    def get_last_pipeline_run(self, tenant_id: str) -> Optional[str]:
        sql = f"""
        SELECT MAX(run_date) AS last_run
        FROM `{self._dataset}.pipeline_run_logs`
        WHERE tenant_id = '{tenant_id}'
        """
        rows = self._query(sql)
        return str(rows[0]["last_run"]) if rows and rows[0]["last_run"] else None
