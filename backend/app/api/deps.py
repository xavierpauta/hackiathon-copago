"""Dependency factories para FastAPI.

Fase 1+2 expone solo registry/settings. Fase 3+ agregará get_llm_provider
y get_agent_runner.
"""
from fastapi import Depends, Request

from app.config import Settings, get_settings
from app.engines.registry import EngineRegistry


def get_app_settings() -> Settings:
    return get_settings()


def get_registry(request: Request) -> EngineRegistry:
    registry: EngineRegistry | None = getattr(request.app.state, "registry", None)
    if registry is None:
        # Defensa: si lifespan no corrió (raro), construir registry on-demand.
        from app.engines.registry import build_default_registry

        registry = EngineRegistry(build_default_registry())
        request.app.state.registry = registry
    return registry


# Placeholders Fase 3 — se completan en LLM/Agent apply
def get_llm_provider(settings: Settings = Depends(get_app_settings)):
    raise NotImplementedError("LLM provider se cablea en Fase 3 (LLM + Agent runner).")


def get_agent_runner(settings: Settings = Depends(get_app_settings)):
    raise NotImplementedError("Agent runner se cablea en Fase 3.")
