"""FastAPI app: CORS, exception handlers, lifespan que carga engines."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api.affiliates import router as affiliates_router
from app.api.catalog import router as catalog_router
from app.api.chat import router as chat_router
from app.api.errors import (
    domain_error_handler,
    generic_error_handler,
    validation_error_handler,
)
from app.config import get_settings
from app.domain.exceptions import DomainError, EngineIdCollision
from app.engines.registry import EngineRegistry, build_default_registry

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("copagobot")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info("Boot — LLM provider configurado: %s", settings.llm_provider)
    try:
        engines = build_default_registry()
        registry = EngineRegistry(engines)
        app.state.registry = registry
        app.state.settings = settings
        logger.info(
            "Engines cargados: %s (afiliados totales: %d)",
            registry.codes(),
            sum(len(e.listar_afiliados_ids()) for e in registry.all()),
        )
    except EngineIdCollision as exc:
        logger.critical("FATAL: colisión de IDs entre engines: %s", exc.message)
        raise
    yield
    logger.info("Shutdown")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="CopagoBot API",
        version="0.1.0",
        description="API para el asistente conversacional de copago — hackIAthon Viamatica Ecuador",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, generic_error_handler)

    @app.get("/api/health")
    def health():
        registry: EngineRegistry | None = getattr(app.state, "registry", None)
        return {
            "status": "ok",
            "provider": settings.llm_provider,
            "engines": registry.codes() if registry else [],
            "version": app.version,
        }

    # Routers de Fase 3+4
    app.include_router(chat_router)
    app.include_router(affiliates_router)
    app.include_router(catalog_router)

    return app


app = create_app()
