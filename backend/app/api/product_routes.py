from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from app.models.response_models import (
    ProductRankingResponse,
    ProductAspectsResponse,
    AttributionResponse,
)
from app.services.bigquery_service import BigQueryService
from app.core.redis_cache import RedisCache
import logging

logger = logging.getLogger(__name__)
router = APIRouter()
bq = BigQueryService()
cache = RedisCache()


@router.get("/top/{tenant_id}", response_model=ProductRankingResponse)
async def get_top_products(
    tenant_id: str,
    date: Optional[str] = Query(None, description="YYYY-MM-DD. Mặc định: ngày gần nhất"),
    limit: int = Query(10, ge=1, le=50),
):
    cache_key = f"top_products:{tenant_id}:{date}:{limit}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    rows = bq.get_top_products(tenant_id, date, limit)
    if not rows:
        raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu")

    result = ProductRankingResponse(
        date=str(rows[0].get("ranking_date", "")),
        category=None,
        tenant_id=tenant_id,
        products=rows,
    )
    cache.set(cache_key, result.dict(), ttl=3600)
    return result


@router.get("/{product_name}/aspects", response_model=ProductAspectsResponse)
async def get_product_aspects(
    product_name: str,
    tenant_id: str = Query(...),
    date_from: str = Query(..., description="YYYY-MM-DD"),
    date_to: str = Query(..., description="YYYY-MM-DD"),
):
    cache_key = f"aspects:{product_name}:{tenant_id}:{date_from}:{date_to}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    rows = bq.get_product_aspects(product_name, tenant_id, date_from, date_to)
    if not rows:
        raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu khía cạnh")

    return ProductAspectsResponse(
        product_name=product_name,
        tenant_id=tenant_id,
        date_from=date_from,
        date_to=date_to,
        aspects=rows,
    )


@router.get("/{product_name}/attribution")
async def get_product_attribution(
    product_name: str,
    tenant_id: str = Query(...),
):
    rows = bq.get_attribution_events(product_name, tenant_id)
    if not rows:
        raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu attribution")
    return {"product_name": product_name, "tenant_id": tenant_id, "events": rows}
