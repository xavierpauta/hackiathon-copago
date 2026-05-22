"""GET /api/catalog/* — endpoints de catálogo unificado entre engines.

Útil para que el frontend muestre selects de especialidades / hospitales sin
necesidad de un afiliado activo.
"""
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from app.api.deps import get_registry
from app.domain.models import Hospital
from app.engines.registry import EngineRegistry


class HospitalEnriched(BaseModel):
    """Hospital + códigos identificadores de la aseguradora que lo lista.

    Un mismo hospital puede estar en varias redes; lo devolvemos enriquecido
    para que el frontend sepa a qué engine pertenece cada entrada.
    """

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )

    hospital: Hospital
    aseguradora_codigo: str
    aseguradora_nombre: str


class SpecialtiesResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    items: list[str]
    total: int


class HospitalsResponse(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    items: list[HospitalEnriched]
    total: int


router = APIRouter(prefix="/api/catalog", tags=["catalog"])


@router.get(
    "/specialties",
    response_model=SpecialtiesResponse,
    response_model_by_alias=True,
)
async def list_specialties(
    registry: EngineRegistry = Depends(get_registry),
) -> SpecialtiesResponse:
    """Unión ordenada de especialidades de todos los engines."""
    todas: set[str] = set()
    for engine in registry.all():
        todas.update(engine.listar_especialidades())
    items = sorted(todas)
    return SpecialtiesResponse(items=items, total=len(items))


@router.get(
    "/hospitals",
    response_model=HospitalsResponse,
    response_model_by_alias=True,
)
async def list_hospitals(
    ciudad: str | None = Query(default=None),
    especialidad: str | None = Query(default=None),
    aseguradora: str | None = Query(default=None, description="Filtrar por codigo de engine"),
    registry: EngineRegistry = Depends(get_registry),
) -> HospitalsResponse:
    """Lista hospitales de todos los engines (o filtrados por aseguradora).

    Excluye automáticamente los FUERA_DE_RED (lo hace cada engine.listar_hospitales).
    """
    out: list[HospitalEnriched] = []
    for engine in registry.all():
        if aseguradora and engine.codigo != aseguradora:
            continue
        hospitales = engine.listar_hospitales(especialidad=especialidad, ciudad=ciudad)
        for h in hospitales:
            out.append(
                HospitalEnriched(
                    hospital=h,
                    aseguradora_codigo=engine.codigo,
                    aseguradora_nombre=engine.nombre,
                )
            )
    return HospitalsResponse(items=out, total=len(out))
