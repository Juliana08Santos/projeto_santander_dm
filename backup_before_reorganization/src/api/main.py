"""
FastAPI REST API - Serving Layer
API REST para consultas à Lambda Architecture

Endpoints:
- GET /health - Health check
- GET /api/v1/tickers/{ticker} - Dados de um ticker
- GET /api/v1/tickers/{ticker}/historical - Série histórica
- GET /api/v1/compare - Comparação múltiplos tickers
- GET /api/v1/metrics/{ticker} - Métricas agregadas
- GET /api/v1/status - Status da arquitetura Lambda

Observabilidade:
- Tracing distribuído: Todos os endpoints rastreados no Jaeger
- Métricas Prometheus: /api/v1/metrics
- Latência P50/P95/P99 visível no Jaeger UI
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List, Optional
from datetime import datetime
import logging

from src.orchestration.lambda_architecture import LambdaArchitecture
from src.utils.logger import get_logger

# Observabilidade: Tracing Distribuído (GAP-006)
from src.observability import setup_tracing, instrument_all, get_current_trace_id

logger = get_logger(__name__)

# ============================================================================
# SETUP TRACING DISTRIBUÍDO
# ============================================================================
# Inicializa OpenTelemetry com Jaeger
# Jaeger UI: http://localhost:16686
setup_tracing(
    service_name="lambda-api",
    service_version="1.0.0",
    jaeger_endpoint="http://localhost:4317"
)

# Create FastAPI app
app = FastAPI(
    title="Stock Data API - Lambda Architecture",
    description="API REST para consultas à Lambda Architecture com Batch + Speed layers",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Instrumentação automática: todos os endpoints terão spans no Jaeger
instrument_all(app)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Lambda Architecture
lambda_arch = LambdaArchitecture()


@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    trace_id = get_current_trace_id()
    logger.info(f"API starting up [trace_id={trace_id}]")
    try:
        # Initialize batch layer
        lambda_arch.initialize_batch_layer()
        
        # Start speed layer
        lambda_arch.start_speed_layer()
        
        logger.info("Lambda Architecture initialized")
    except Exception as e:
        logger.error(f"Failed to initialize Lambda Architecture: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("API shutting down")
    try:
        lambda_arch.stop_speed_layer()
        logger.info("Speed Layer stopped")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    
    Returns:
        Status: OK
    """
    return {
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "service": "stock-data-api"
    }


@app.get("/api/v1/tickers/{ticker}")
async def get_ticker_data(
    ticker: str,
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    include_realtime: bool = Query(True, description="Include real-time data from Speed Layer")
):
    """
    Get data for a specific ticker
    
    Args:
        ticker: Ticker symbol (e.g., PETR4.SA)
        start_date: Start date filter (optional)
        end_date: End date filter (optional)
        include_realtime: Include real-time data
    
    Returns:
        Ticker data from Batch + Speed layers
    """
    try:
        # Parse dates
        start_dt = datetime.fromisoformat(start_date) if start_date else None
        end_dt = datetime.fromisoformat(end_date) if end_date else None
        
        # Query Lambda Architecture
        result = lambda_arch.query(
            'ticker',
            ticker=ticker,
            start_date=start_dt,
            end_date=end_dt,
            include_realtime=include_realtime
        )
        
        return JSONResponse(
            content=result,
            headers={
                "X-Source": result['source'],
                "X-Cache-Hit": str(result['cache_hit']),
                "X-Latency-Ms": str(result['latency_ms'])
            }
        )
    
    except Exception as e:
        logger.error(f"Error fetching ticker data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/tickers/{ticker}/historical")
async def get_historical_data(
    ticker: str,
    days: int = Query(30, description="Number of days to retrieve", ge=1, le=365)
):
    """
    Get historical data for a ticker
    
    Args:
        ticker: Ticker symbol
        days: Number of days to retrieve
    
    Returns:
        Historical data from Batch Layer
    """
    try:
        from datetime import timedelta
        
        start_date = datetime.now() - timedelta(days=days)
        
        result = lambda_arch.query(
            'ticker',
            ticker=ticker,
            start_date=start_date,
            include_realtime=False
        )
        
        return JSONResponse(content=result)
    
    except Exception as e:
        logger.error(f"Error fetching historical data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/compare")
async def compare_tickers(
    tickers: List[str] = Query(..., description="List of tickers to compare")
):
    """
    Compare multiple tickers
    
    Args:
        tickers: List of ticker symbols
    
    Returns:
        Comparison data from Speed Layer
    """
    try:
        if not tickers or len(tickers) < 2:
            raise HTTPException(status_code=400, detail="At least 2 tickers required")
        
        if len(tickers) > 10:
            raise HTTPException(status_code=400, detail="Maximum 10 tickers allowed")
        
        result = lambda_arch.query('comparison', tickers=tickers)
        
        return JSONResponse(content=result)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error comparing tickers: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/metrics/{ticker}")
async def get_metrics(
    ticker: str,
    aggregation: str = Query('daily', description="Aggregation type", regex="^(daily|weekly|monthly)$")
):
    """
    Get aggregated metrics for a ticker
    
    Args:
        ticker: Ticker symbol
        aggregation: Aggregation type (daily, weekly, monthly)
    
    Returns:
        Aggregated metrics from Batch Layer
    """
    try:
        result = lambda_arch.query(
            'aggregated',
            ticker=ticker,
            metric_type=aggregation
        )
        
        return JSONResponse(content=result)
    
    except Exception as e:
        logger.error(f"Error fetching metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/status")
async def get_system_status():
    """
    Get Lambda Architecture status
    
    Returns:
        Status of all layers
    """
    try:
        status = lambda_arch.get_status()
        return JSONResponse(content=status)
    
    except Exception as e:
        logger.error(f"Error fetching status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/metrics")
async def prometheus_metrics():
    """
    Prometheus metrics endpoint
    
    Returns:
        Metrics in Prometheus format
    """
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    from fastapi import Response
    
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "error": "Not Found",
            "message": "The requested resource was not found",
            "path": str(request.url)
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "message": "An unexpected error occurred"
        }
    )


# Run with: uvicorn src.api.main:app --reload --port 8000
if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*60)
    print("Starting Stock Data API - Lambda Architecture")
    print("="*60)
    print("\nEndpoints:")
    print("  - http://localhost:8000/docs (Swagger UI)")
    print("  - http://localhost:8000/redoc (ReDoc)")
    print("  - http://localhost:8000/health")
    print("  - http://localhost:8000/api/v1/status")
    print("\n" + "="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
