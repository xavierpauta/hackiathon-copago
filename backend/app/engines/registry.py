"""Registry de engines. El orden importa: resolve() devuelve el primer hit."""
from app.domain.exceptions import EngineIdCollision
from app.engines.base import InsuranceEngine
from app.engines.del_sur import AseguradoraDelSurEngine
from app.engines.salud_esperanza import SaludEsperanzaEngine


def build_default_registry() -> list[InsuranceEngine]:
    return [
        AseguradoraDelSurEngine(),
        SaludEsperanzaEngine(),
    ]


class EngineRegistry:
    """Registry de engines con resolve por id_afiliado.

    Validación de no-colisión se ejecuta al construir; si dos engines reportan
    el mismo id en `listar_afiliados_ids()`, levanta EngineIdCollision (boot fail-fast).
    """

    def __init__(self, engines: list[InsuranceEngine]) -> None:
        self.engines = engines
        self._validate_no_collision()
        self._by_id: dict[str, InsuranceEngine] = {}
        for engine in engines:
            for aid in engine.listar_afiliados_ids():
                self._by_id[str(aid).strip()] = engine

    def _validate_no_collision(self) -> None:
        seen: dict[str, str] = {}
        for engine in self.engines:
            for aid in engine.listar_afiliados_ids():
                key = str(aid).strip()
                if key in seen:
                    raise EngineIdCollision(
                        f"id_afiliado {key} colisiona entre engines '{seen[key]}' y '{engine.codigo}'",
                        details={"id_afiliado": key, "engines": [seen[key], engine.codigo]},
                    )
                seen[key] = engine.codigo

    def resolve(self, id_afiliado: str) -> InsuranceEngine | None:
        if not id_afiliado:
            return None
        return self._by_id.get(str(id_afiliado).strip())

    def all(self) -> list[InsuranceEngine]:
        return list(self.engines)

    def codes(self) -> list[str]:
        return [e.codigo for e in self.engines]


# Helpers convenientes (modo función) para los tests / scripts
_default_registry: EngineRegistry | None = None


def get_default_registry() -> EngineRegistry:
    global _default_registry
    if _default_registry is None:
        _default_registry = EngineRegistry(build_default_registry())
    return _default_registry


def resolve_engine(id_afiliado: str) -> InsuranceEngine | None:
    return get_default_registry().resolve(id_afiliado)


def get_all_engines() -> list[InsuranceEngine]:
    return get_default_registry().all()
