"""InsuranceEngine ABC — contrato pluggable que cada aseguradora implementa."""
from abc import ABC, abstractmethod

from app.domain.models import (
    Afiliado,
    Branding,
    ComparacionResult,
    CopagoBreakdown,
    Hospital,
    NoCubiertoResult,
    Procedimiento,
)

CopagoResultUnion = CopagoBreakdown | NoCubiertoResult


class InsuranceEngine(ABC):
    """Contrato que toda aseguradora debe cumplir.

    Cada implementación carga sus datos al __init__ desde `app/data/<codigo>/*.json`
    y los mantiene en memoria (sin DB). El registry itera engines llamando
    `get_afiliado(id)` para resolver a qué aseguradora pertenece un id.
    """

    nombre: str
    codigo: str
    branding: Branding

    @abstractmethod
    def get_branding(self) -> Branding: ...

    @abstractmethod
    def get_afiliado(self, id_afiliado: str) -> Afiliado | None:
        """Busca por id_afiliado. Retorna None si no existe (NO lanza)."""

    @abstractmethod
    def listar_afiliados_ids(self) -> list[str]:
        """Para validación de colisiones de id entre engines al boot."""

    @abstractmethod
    def listar_hospitales(
        self,
        especialidad: str | None = None,
        ciudad: str | None = None,
    ) -> list[Hospital]: ...

    @abstractmethod
    def listar_especialidades(self) -> list[str]: ...

    @abstractmethod
    def buscar_procedimiento(self, codigo_o_alias: str) -> Procedimiento | None: ...

    @abstractmethod
    def calcular_copago(
        self,
        id_afiliado: str,
        hospital_id: str,
        procedimiento_codigo: str,
    ) -> CopagoResultUnion: ...

    @abstractmethod
    def comparar_hospitales(
        self,
        id_afiliado: str,
        procedimiento_codigo: str,
        ciudad: str | None = None,
    ) -> ComparacionResult: ...
