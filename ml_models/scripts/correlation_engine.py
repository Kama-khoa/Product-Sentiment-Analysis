import os
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List

import numpy as np
import ruptures as rpt
from google.cloud import bigquery


@dataclass
class BreakPoint:
    date: str
    before_sentiment: float
    after_sentiment: float
    magnitude: float


@dataclass
class CausalEvent:
    event_id: str
    product_id: str
    event_date: str
    attribution_score: float
    explanation: str
    viral_video_id: str


class CorrelationEngine:

    _CHANGE_THRESHOLD = 0.25
    _VIRAL_VIEW_THRESHOLD = 100_000
    _WINDOW_DAYS = 7

    def __init__(self, project_id: str, dataset_id: str, gemini_api_key: str):
        self._bq = bigquery.Client(project=project_id)
        self._dataset = dataset_id
        self._gemini_api_key = gemini_api_key

    def detect_breakpoints(self, product_id: str) -> List[BreakPoint]:
        rows = self._fetch_sentiment_series(product_id)
        if len(rows) < 14:
            return []

        dates = [r["mention_date"] for r in rows]
        scores = np.array([float(r["avg_sentiment"]) for r in rows])

        model = rpt.Pelt(model="rbf").fit(scores)
        change_indices = model.predict(pen=3)

        breakpoints = []
        for idx in change_indices[:-1]:
            if idx < 2 or idx >= len(scores) - 2:
                continue
            before_mean = float(np.mean(scores[max(0, idx - 5):idx]))
            after_mean = float(np.mean(scores[idx:min(len(scores), idx + 5)]))
            magnitude = abs(after_mean - before_mean)
            if magnitude >= self._CHANGE_THRESHOLD:
                breakpoints.append(BreakPoint(
                    date=str(dates[idx]),
                    before_sentiment=before_mean,
                    after_sentiment=after_mean,
                    magnitude=magnitude,
                ))
        return breakpoints

    def find_correlated_events(
        self, product_id: str, breakpoints: List[BreakPoint]
    ) -> List[CausalEvent]:
        events = []
        for bp in breakpoints:
            viral_videos = self._find_viral_videos_near(product_id, bp.date)
            for video in viral_videos:
                score = self._compute_attribution_score(bp, video)
                explanation = self._generate_explanation(bp, video)
                events.append(CausalEvent(
                    event_id=f"{product_id}_{bp.date}_{video['video_id']}",
                    product_id=product_id,
                    event_date=bp.date,
                    attribution_score=score,
                    explanation=explanation,
                    viral_video_id=video["video_id"],
                ))
        return events

    def _fetch_sentiment_series(self, product_id: str) -> List[Dict]:
        sql = f"""
            SELECT mention_date, AVG(sentiment_score) as avg_sentiment
            FROM `{self._dataset}.fact_product_mentions`
            WHERE product_id = '{product_id}'
            GROUP BY mention_date
            ORDER BY mention_date
        """
        return [dict(row) for row in self._bq.query(sql).result()]

    def _find_viral_videos_near(
        self, product_id: str, breakpoint_date: str
    ) -> List[Dict]:
        sql = f"""
            SELECT DISTINCT v.video_id, v.title, v.view_count, v.published_at
            FROM `{self._dataset}.stg_youtube_videos` v
            JOIN `{self._dataset}.fact_product_mentions` m ON v.video_id = m.video_id
            WHERE m.product_id = '{product_id}'
              AND v.view_count >= {self._VIRAL_VIEW_THRESHOLD}
              AND DATE(v.published_at) BETWEEN
                  DATE_SUB('{breakpoint_date}', INTERVAL {self._WINDOW_DAYS} DAY)
                  AND DATE_ADD('{breakpoint_date}', INTERVAL {self._WINDOW_DAYS} DAY)
            ORDER BY v.view_count DESC
            LIMIT 5
        """
        return [dict(row) for row in self._bq.query(sql).result()]

    def _compute_attribution_score(
        self, bp: BreakPoint, video: Dict
    ) -> float:
        direction_alignment = 1.0 if (bp.after_sentiment > bp.before_sentiment and bp.magnitude > 0) else 0.5
        temporal_proximity = 1.0
        return round(temporal_proximity * 0.5 + direction_alignment * 0.5, 4)

    def _generate_explanation(self, bp: BreakPoint, video: Dict) -> str:
        import google.generativeai as genai
        genai.configure(api_key=self._gemini_api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        direction = "tích cực" if bp.after_sentiment > bp.before_sentiment else "tiêu cực"
        prompt = (
            f"Viết 2-3 câu tiếng Việt giải thích tương quan giữa video YouTube "
            f"'{video['title']}' ({video['view_count']:,} lượt xem) "
            f"và sự thay đổi sentiment {direction} (magnitude: {bp.magnitude:.2f}) "
            f"xảy ra vào {bp.date}. Dùng ngôn ngữ có điều kiện: 'có thể', 'tương quan'."
        )
        try:
            response = model.generate_content(prompt)
            return response.text.strip()
        except Exception:
            return f"Video '{video['title']}' có thể tương quan với thay đổi sentiment vào {bp.date}."
