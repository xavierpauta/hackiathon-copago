"""GET /api/affiliates/{id_afiliado} — devuelve afiliado + branding del engine."""
from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from app.api.deps import get_registry
from app.domain.exceptions import AfiliadoNoEncontrado
from app.domain.models import Afiliado, Branding
from app.engines.registry import EngineRegistry


class AffiliateResponse(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    afiliado: Afiliado
    branding: Branding
    aseguradora: dict[str, Any]


router = APIRouter(prefix="/api/affiliates", tags=["affiliates"])


@router.get("/{id_afiliado}", response_model=AffiliateResponse, response_model_by_alias=True)
async def get_affiliate(
    id_afiliado: str,
    registry: EngineRegistry = Depends(get_registry),
) -> AffiliateResponse:
    engine = registry.resolve(id_afiliado)
    if engine is None:
        raise AfiliadoNoEncontrado(
            f"No encontramos el afiliado {id_afiliado} en ninguna aseguradora registrada.",
            details={"id_afiliado": id_afiliado},
        )
    afiliado = engine.get_afiliado(id_afiliado)
    if afiliado is None:
        raise AfiliadoNoEncontrado(
            f"No encontramos el afiliado {id_afiliado} en {engine.nombre}.",
            details={"id_afiliado": id_afiliado},
        )
    return AffiliateResponse(
        afiliado=afiliado,
        branding=engine.get_branding(),
        aseguradora={"codigo": engine.codigo, "nombre": engine.nombre},
    )
