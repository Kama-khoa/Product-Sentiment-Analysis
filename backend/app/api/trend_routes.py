from fastapi import APIRouter, Query, HTTPException
from app.models.response_models import TrendForecastResponse
from app.services.bigquery_service import BigQueryService
from app.core.redis_cache import RedisCache
import logging

logger = logging.getLogger(__name__)
router = APIRouter()
bq = BigQueryService()
cache = RedisCache()


@router.get("/{product_name}/forecast", response_model=TrendForecastResponse)
async def get_trend_forecast(
    product_name: str,
    tenant_id: str = Query(...),
):
    cache_key = f"forecast:{product_name}:{tenant_id}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    rows = bq.get_trend_forecast(product_name, tenant_id)
    if not rows:
        raise HTTPException(status_code=404, detail="Không tìm thấy dự đoán trend")

    result = TrendForecastResponse(
        product_name=product_name,
        tenant_id=tenant_id,
        forecast_days=len(rows),
        forecast=rows,
    )
    cache.set(cache_key, result.dict(), ttl=21600)
    return result
