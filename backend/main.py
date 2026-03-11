import os
import logging
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from app.api.product_routes import router as product_router
from app.api.trend_routes import router as trend_router
from app.core.security import verify_api_key
from app.models.response_models import HealthResponse
from app.services.bigquery_service import BigQueryService

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Sentiment Intelligence Platform API",
    description="B2B SaaS API cho phân tích cảm xúc theo khía cạnh",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    product_router,
    prefix="/api/products",
    tags=["products"],
    dependencies=[Depends(verify_api_key)],
)
app.include_router(
    trend_router,
    prefix="/api/trends",
    tags=["trends"],
    dependencies=[Depends(verify_api_key)],
)


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    bq = BigQueryService()
    tenant_id = os.environ.get("DEFAULT_TENANT_ID", "demo")
    last_run = bq.get_last_pipeline_run(tenant_id)
    return HealthResponse(
        status="ok",
        version="1.0.0",
        last_pipeline_run=last_run,
    )
