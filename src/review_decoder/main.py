from asyncio import to_thread
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import perf_counter

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from starlette.middleware.base import RequestResponseEndpoint

from review_decoder.config import get_settings
from review_decoder.routers import auth, info, predictions
from review_decoder.services.ml import ReviewClassifier


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    engine = create_async_engine(
        settings.database_url, pool_pre_ping=True, hide_parameters=True
    )
    try:
        app.state.classifier = await to_thread(ReviewClassifier, settings.model_path)
        app.state.sessions = async_sessionmaker(
            engine, expire_on_commit=False, autoflush=False
        )
        app.state.calls = []
        yield
    finally:
        await engine.dispose()
        get_settings.cache_clear()


app = FastAPI(
    title="Review Decoder",
    lifespan=lifespan,
)

app.include_router(info.router)
app.include_router(predictions.router)
app.include_router(auth.router)


@app.exception_handler(ConnectionError)
@app.exception_handler(TimeoutError)
@app.exception_handler(SQLAlchemyError)
async def database_error(
    request: Request, exc: SQLAlchemyError | ConnectionError | TimeoutError
) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "Database unavailable"})


@app.middleware("http")
async def measure_time(
    request: Request,
    call_next: RequestResponseEndpoint,
) -> Response:
    if request.method != "POST" or request.url.path != "/forward":
        return await call_next(request)

    start = perf_counter()
    success = False

    try:
        response = await call_next(request)
        success = response.status_code == 200
        return response
    finally:
        duration_ms = (perf_counter() - start) * 1000
        request.app.state.calls.append((duration_ms, success))
