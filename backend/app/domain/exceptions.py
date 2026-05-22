"""Excepciones de dominio. Cada una declara `code` y `http_status` para mapeo HTTP."""


class DomainError(Exception):
    code: str = "DOMAIN_ERROR"
    http_status: int = 400
    details: dict

    def __init__(self, message: str = "", details: dict | None = None) -> None:
        super().__init__(message or self.code)
        self.message = message or self.code
        self.details = details or {}


class AfiliadoNoEncontrado(DomainError):
    code = "AFILIADO_NO_ENCONTRADO"
    http_status = 404


class HospitalNoEncontrado(DomainError):
    code = "HOSPITAL_NO_ENCONTRADO"
    http_status = 404


class ProcedimientoNoEncontrado(DomainError):
    code = "PROCEDIMIENTO_NO_ENCONTRADO"
    http_status = 404


class EngineNoResuelto(DomainError):
    code = "ENGINE_NO_RESUELTO"
    http_status = 422


class ToolNotFound(DomainError):
    code = "TOOL_NOT_FOUND"
    http_status = 400


class LLMProviderError(DomainError):
    code = "LLM_STREAM_ERROR"
    http_status = 502


class LLMTimeout(LLMProviderError):
    code = "LLM_TIMEOUT"
    http_status = 504


class InvalidRequest(DomainError):
    code = "INVALID_REQUEST"
    http_status = 400


class EngineIdCollision(DomainError):
    """Colisión de id_afiliado entre engines registrados. Lanzada en boot."""
    code = "ENGINE_ID_COLLISION"
    http_status = 500
