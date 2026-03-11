from pydantic import BaseModel
from typing import List, Optional


class AspectScore(BaseModel):
    aspect_l1: str
    aspect_l2: Optional[str]
    sentiment_score: float
    sentiment_label: str
    mention_count: int


class ProductRankingItem(BaseModel):
    rank: int
    product_name: str
    bayesian_score: float
    controversy_index: float
    controversy_level: str
    mention_count: int
    trend: Optional[str] = None


class ProductRankingResponse(BaseModel):
    date: str
    category: Optional[str]
    tenant_id: str
    products: List[ProductRankingItem]


class ProductAspectsResponse(BaseModel):
    product_name: str
    tenant_id: str
    date_from: str
    date_to: str
    aspects: List[AspectScore]


class CausalEvent(BaseModel):
    event_date: str
    event_type: str
    event_description: str
    event_magnitude: Optional[float]
    attribution_score: float
    interpretation: str
    source_url: Optional[str]


class AttributionResponse(BaseModel):
    product_name: str
    aspect: Optional[str]
    breakpoint_date: str
    sentiment_before: float
    sentiment_after: float
    sentiment_change: float
    explanation: str
    top_events: List[CausalEvent]


class ForecastPoint(BaseModel):
    forecast_date: str
    predicted_volume: int
    lower_bound: int
    upper_bound: int


class TrendForecastResponse(BaseModel):
    product_name: str
    tenant_id: str
    forecast_days: int
    forecast: List[ForecastPoint]


class HealthResponse(BaseModel):
    status: str
    version: str
    last_pipeline_run: Optional[str]
