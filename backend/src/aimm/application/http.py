"""HTTP-transport: invoer valideren, use-cases aanroepen, resultaten en fouten vertalen."""

import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import Any
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from aimm.application import use_cases
from aimm.application.bootstrap import Runtime
from aimm.application.config import ConfigurationError, Settings, load_settings
from aimm.securities.contracts import Security, SecurityNotFoundError

logger = logging.getLogger("aimm.http")

_request_id: ContextVar[str] = ContextVar("request_id", default="-")


class _RequestIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = _request_id.get()
        return True


def _configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.addFilter(_RequestIdFilter())
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s [%(request_id)s] %(message)s")
    )
    app_logger = logging.getLogger("aimm")
    app_logger.handlers = [handler]
    app_logger.setLevel(level)
    app_logger.propagate = False


class SecurityResponse(BaseModel):
    id: UUID
    name: str
    symbol: str
    exchange: str
    currency: str
    is_fictitious: bool

    @classmethod
    def from_contract(cls, security: Security) -> SecurityResponse:
        return cls(
            id=security.id,
            name=security.name,
            symbol=security.symbol,
            exchange=security.exchange,
            currency=security.currency,
            is_fictitious=security.is_fictitious,
        )


class HealthResponse(BaseModel):
    status: str


def create_app() -> FastAPI:
    try:
        settings = load_settings()
    except ConfigurationError as error:
        raise SystemExit(str(error)) from None
    _configure_logging(settings.log_level)
    return build_app(Runtime(settings))


def openapi_document() -> dict[str, Any]:
    """Het OpenAPI-schema, zonder database of configuratie.

    De engine van `Runtime` maakt pas bij gebruik verbinding; het schema bouwen voert
    geen route uit. De placeholder-URL bereikt daarom nooit een database.
    """
    placeholder = Settings(database_url="postgresql+psycopg://openapi.invalid/aimm")
    return build_app(Runtime(placeholder)).openapi()


def build_app(runtime: Runtime) -> FastAPI:
    expected_heads = runtime.expected_migration_heads()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        runtime.dispose()

    app = FastAPI(title="AIMM", version="0.1.0", lifespan=lifespan)

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = uuid4().hex
        token = _request_id.set(request_id)
        started = time.perf_counter()
        try:
            try:
                response = await call_next(request)
            except Exception:
                logger.exception("Onverwachte fout")
                response = JSONResponse(
                    {"detail": "Interne fout", "request_id": request_id}, status_code=500
                )
            response.headers["X-Request-ID"] = request_id
            logger.info(
                "%s %s %s %.0f ms",
                request.method,
                request.url.path,
                response.status_code,
                (time.perf_counter() - started) * 1000,
            )
            return response
        finally:
            _request_id.reset(token)

    @app.exception_handler(OperationalError)
    @app.exception_handler(PoolTimeoutError)
    async def database_unavailable(_: Request, __: Exception) -> JSONResponse:
        logger.warning("Database niet beschikbaar")
        return JSONResponse(
            {"detail": "Database tijdelijk niet beschikbaar", "request_id": _request_id.get()},
            status_code=503,
        )

    # Synchrone routes: FastAPI voert ze in een threadpool uit, buiten de eventloop.
    @app.get("/api/v1/securities")
    def list_securities() -> list[SecurityResponse]:
        securities = use_cases.list_securities(runtime.securities)
        return [SecurityResponse.from_contract(security) for security in securities]

    @app.get("/api/v1/securities/{security_id}", responses={404: {"description": "Onbekend"}})
    def get_security(security_id: UUID) -> SecurityResponse:
        try:
            security = use_cases.get_security(runtime.securities, security_id)
        except SecurityNotFoundError:
            raise HTTPException(status_code=404, detail="Effect niet gevonden") from None
        return SecurityResponse.from_contract(security)

    @app.get("/health/live")
    def live() -> HealthResponse:
        return HealthResponse(status="live")

    @app.get("/health/ready", responses={503: {"model": HealthResponse}})
    def ready() -> JSONResponse:
        if runtime.database_ready(expected_heads):
            return JSONResponse({"status": "ready"})
        return JSONResponse({"status": "not_ready"}, status_code=503)

    return app
