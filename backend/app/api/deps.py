"""Dependency factories para FastAPI.

Fase 1+2 expone registry/settings. Fase 3 agrega LLM provider + agent runner
(memoizados via `@lru_cache`).
"""
from functools import lru_cache

from fastapi import Depends, Request

from app.agent.runner import AgentRunner
from app.config import Settings, get_settings
from app.engines.registry import EngineRegistry, get_default_registry
from app.llm.anthropic_provider import AnthropicProvider
from app.llm.base import LLMProvider
from app.llm.openai_provider import OpenAIProvider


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


@lru_cache(maxsize=1)
def _build_llm_provider() -> LLMProvider:
    """Construye el provider singleton según LLM_PROVIDER en settings."""
    settings = get_settings()
    provider = (settings.llm_provider or "openai").lower()
    if provider == "openai":
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.llm_model or "gpt-4o-mini",
        )
    if provider == "anthropic":
        return AnthropicProvider(
            api_key=settings.anthropic_api_key,
            model=settings.llm_model or "claude-haiku-4-5-20251001",
        )
    raise ValueError(
        f"LLM_PROVIDER desconocido: '{settings.llm_provider}'. Use 'openai' o 'anthropic'."
    )


@lru_cache(maxsize=1)
def _build_agent_runner() -> AgentRunner:
    """AgentRunner singleton (LLM + registry compartidos)."""
    settings = get_settings()
    llm = _build_llm_provider()
    return AgentRunner(
        llm=llm,
        registry=get_default_registry(),
        max_iterations=settings.agent_max_iters,
        max_history=settings.agent_history_limit,
    )


def get_llm_provider(settings: Settings = Depends(get_app_settings)) -> LLMProvider:
    return _build_llm_provider()


def get_agent_runner(settings: Settings = Depends(get_app_settings)) -> AgentRunner:
    return _build_agent_runner()
