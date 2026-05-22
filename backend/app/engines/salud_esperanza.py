"""SaludEsperanzaEngine — implementación FIJO.

Diferencia con del_sur: `calcular_copago` busca tarifa fija en `plan.copagos_fijos`
(con fallback por especialidad) y aplica multiplicador por tier.
"""
import json
import unicodedata
from datetime import date
from pathlib import Path

from app.domain.exceptions import (
    AfiliadoNoEncontrado,
    HospitalNoEncontrado,
    ProcedimientoNoEncontrado,
)
from app.domain.models import (
    Afiliado,
    Branding,
    ComparacionItem,
    ComparacionResult,
    CopagoBreakdown,
    Hospital,
    NoCubiertoMotivo,
    NoCubiertoResult,
    Plan,
    Procedimiento,
    Tier,
    TipoAtencion,
    TipoCopago,
)
from app.engines.base import CopagoResultUnion, InsuranceEngine

_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "salud_esperanza"


def _normalizar(texto: str) -> str:
    t = (texto or "").lower().strip()
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c))


def _load_json(name: str) -> dict:
    with (_DATA_DIR / name).open("r", encoding="utf-8") as f:
        return json.load(f)


class SaludEsperanzaEngine(InsuranceEngine):
    nombre = "Salud Esperanza"
    codigo = "salud_esperanza"

    def __init__(self) -> None:
        self.branding = Branding(
            aseguradora_codigo="salud_esperanza",
            aseguradora_nombre="Salud Esperanza",
            slogan="Tu salud, nuestra prioridad",
            color_primario="#2D7A4F",
            color_acento="#E8A33D",
        )

        raw_planes = _load_json("planes.json")
        self._planes: dict[str, Plan] = {
            k: Plan.model_validate(v) for k, v in raw_planes.items()
        }

        raw_afiliados = _load_json("afiliados.json")
        self._afiliados: dict[str, Afiliado] = {}
        for k, v in raw_afiliados.items():
            plan = self._planes[v["planCodigo"]]
            self._afiliados[k] = Afiliado.model_validate({
                **v,
                "plan": plan.model_dump(by_alias=True),
            })

        raw_hosp = _load_json("hospitales.json")
        self._hospitales: dict[str, Hospital] = {
            k: Hospital.model_validate(v) for k, v in raw_hosp.items()
        }

        raw_proc = _load_json("procedimientos.json")
        self._procedimientos: dict[str, Procedimiento] = {
            k: Procedimiento.model_validate(v) for k, v in raw_proc.items()
        }

    # ------------------------------------------------------------------ #
    def get_branding(self) -> Branding:
        return self.branding

    def get_afiliado(self, id_afiliado: str) -> Afiliado | None:
        return self._afiliados.get(str(id_afiliado).strip())

    def listar_afiliados_ids(self) -> list[str]:
        return list(self._afiliados.keys())

    def listar_especialidades(self) -> list[str]:
        s: set[str] = set()
        for h in self._hospitales.values():
            s.update(h.especialidades)
        return sorted(s)

    def listar_hospitales(
        self,
        especialidad: str | None = None,
        ciudad: str | None = None,
    ) -> list[Hospital]:
        esp_n = _normalizar(especialidad) if especialidad else None
        ciu_n = _normalizar(ciudad) if ciudad else None

        out: list[Hospital] = []
        for h in self._hospitales.values():
            if h.tier_red == Tier.FUERA_DE_RED:
                continue
            if esp_n and not any(esp_n in _normalizar(e) for e in h.especialidades):
                continue
            if ciu_n and _normalizar(h.ciudad) != ciu_n:
                continue
            out.append(h)

        out.sort(key=lambda h: (0 if h.tier_red == Tier.PREFERENTE else 1, h.nombre))
        return out

    def buscar_procedimiento(self, codigo_o_alias: str) -> Procedimiento | None:
        if not codigo_o_alias:
            return None
        q = _normalizar(codigo_o_alias)

        for p in self._procedimientos.values():
            if _normalizar(p.codigo) == q:
                return p

        matches: list[Procedimiento] = []
        for p in self._procedimientos.values():
            haystack = [p.codigo, p.nombre, *p.sinonimos]
            if any(q in _normalizar(h) for h in haystack):
                matches.append(p)
        if matches:
            matches.sort(key=lambda p: p.codigo)
            return matches[0]
        return None

    def _lookup_copago_fijo(self, plan: Plan, proc: Procedimiento) -> float | None:
        """Busca copago fijo por código, luego por especialidad, luego defaults."""
        if not plan.copagos_fijos:
            return None
        fijos = plan.copagos_fijos
        if proc.codigo in fijos:
            return float(fijos[proc.codigo])
        if proc.especialidad in fijos:
            return float(fijos[proc.especialidad])
        default_key = (
            "_default_hospitalario"
            if proc.tipo == TipoAtencion.HOSPITALARIO
            else "_default_ambulatorio"
        )
        if default_key in fijos:
            return float(fijos[default_key])
        return None

    def calcular_copago(
        self,
        id_afiliado: str,
        hospital_id: str,
        procedimiento_codigo: str,
    ) -> CopagoResultUnion:
        afiliado = self._afiliados.get(str(id_afiliado).strip())
        if not afiliado:
            raise AfiliadoNoEncontrado(
                f"Afiliado {id_afiliado} no existe en salud_esperanza",
                details={"id_afiliado": id_afiliado},
            )
        hospital = self._hospitales.get(str(hospital_id).strip())
        if not hospital:
            raise HospitalNoEncontrado(
                f"Hospital {hospital_id} no existe en salud_esperanza",
                details={"hospital_id": hospital_id},
            )
        proc = self._procedimientos.get(str(procedimiento_codigo).strip())
        if not proc:
            raise ProcedimientoNoEncontrado(
                f"Procedimiento {procedimiento_codigo} no existe en salud_esperanza",
                details={"procedimiento_codigo": procedimiento_codigo},
            )

        plan = afiliado.plan

        # FUERA_DE_RED
        if hospital.tier_red == Tier.FUERA_DE_RED and plan.cobertura_fuera_de_red_pct == 0:
            return NoCubiertoResult(
                afiliado_id=afiliado.id_afiliado,
                procedimiento_codigo=proc.codigo,
                hospital_id=hospital.id,
                motivo=NoCubiertoMotivo.FUERA_DE_RED,
                detalle=f"{hospital.nombre} está fuera de la red de su plan {plan.plan_nombre}.",
                sugerencia="Elija un hospital PREFERENTE o PARTICIPANTE.",
            )

        # Hospital no realiza
        if proc.codigo not in hospital.tarifas:
            return NoCubiertoResult(
                afiliado_id=afiliado.id_afiliado,
                procedimiento_codigo=proc.codigo,
                hospital_id=hospital.id,
                motivo=NoCubiertoMotivo.HOSPITAL_NO_OFRECE,
                detalle=f"{hospital.nombre} no realiza {proc.nombre}.",
                sugerencia="Pruebe con otro hospital de la red.",
            )

        # Exclusiones
        excl_norm = [_normalizar(e) for e in plan.exclusiones]
        if (_normalizar(proc.codigo) in excl_norm
                or _normalizar(proc.especialidad) in excl_norm):
            return NoCubiertoResult(
                afiliado_id=afiliado.id_afiliado,
                procedimiento_codigo=proc.codigo,
                hospital_id=hospital.id,
                motivo=NoCubiertoMotivo.EXCLUSION,
                detalle=f"{proc.nombre} no está cubierto por su plan {plan.plan_nombre}.",
                sugerencia="Consulte planes con cobertura extendida.",
                costo_total_paciente=hospital.tarifas[proc.codigo],
            )

        # Carencias
        hoy = date.today()
        for clave, fecha_str in plan.carencias.items():
            clave_n = _normalizar(clave)
            if (clave_n in _normalizar(proc.codigo)
                    or clave_n in _normalizar(proc.especialidad)
                    or (proc.requiere_carencia and clave_n == _normalizar(proc.requiere_carencia))):
                try:
                    fin = date.fromisoformat(fecha_str)
                except ValueError:
                    continue
                if hoy < fin:
                    return NoCubiertoResult(
                        afiliado_id=afiliado.id_afiliado,
                        procedimiento_codigo=proc.codigo,
                        hospital_id=hospital.id,
                        motivo=NoCubiertoMotivo.CARENCIA,
                        detalle=(
                            f"Carencia activa para '{clave}' hasta {fecha_str}. "
                            f"{proc.nombre} aún no está cubierto."
                        ),
                        sugerencia=f"Su cobertura para {clave} inicia el {fecha_str}.",
                    )

        # Cálculo FIJO
        try:
            tarifa = float(hospital.tarifas[proc.codigo])
            copago_base = self._lookup_copago_fijo(plan, proc)
            if copago_base is None:
                return NoCubiertoResult(
                    afiliado_id=afiliado.id_afiliado,
                    procedimiento_codigo=proc.codigo,
                    hospital_id=hospital.id,
                    motivo=NoCubiertoMotivo.HOSPITAL_NO_OFRECE,
                    detalle=f"Su plan no tiene copago fijo definido para {proc.nombre}.",
                    sugerencia="Consulte con su aseguradora.",
                )

            ajuste = 1.0
            if hospital.tier_red == Tier.PARTICIPANTE:
                ajuste = plan.ajuste_tier_participante

            copago_estimado = round(copago_base * ajuste, 2)
            cubierto_seguro = round(max(0.0, tarifa - copago_estimado), 2)
            ahorro = cubierto_seguro

            advertencias: list[str] = []
            if hospital.tier_red == Tier.PARTICIPANTE:
                advertencias.append(
                    f"Hospital PARTICIPANTE: copago ajustado x{ajuste:.1f} (de ${copago_base:.2f} a ${copago_estimado:.2f})."
                )

            return CopagoBreakdown(
                afiliado_id=afiliado.id_afiliado,
                hospital_id=hospital.id,
                hospital_nombre=hospital.nombre,
                procedimiento_codigo=proc.codigo,
                procedimiento_nombre=proc.nombre,
                tipo_copago_aplicado=TipoCopago.FIJO,
                tier_aplicado=hospital.tier_red,
                tarifa_hospital=tarifa,
                copago_fijo_base=copago_base,
                ajuste_por_tier=ajuste,
                copago_estimado=copago_estimado,
                cubierto_por_seguro=cubierto_seguro,
                ahorro_vs_sin_seguro=ahorro,
                advertencias=advertencias,
            )
        except Exception as exc:
            return NoCubiertoResult(
                afiliado_id=afiliado.id_afiliado,
                procedimiento_codigo=proc.codigo,
                hospital_id=hospital.id,
                motivo=NoCubiertoMotivo.ERROR_CALCULO,
                detalle=f"Error inesperado: {exc}",
                sugerencia="Consulte con su aseguradora.",
            )

    def comparar_hospitales(
        self,
        id_afiliado: str,
        procedimiento_codigo: str,
        ciudad: str | None = None,
    ) -> ComparacionResult:
        proc = self._procedimientos.get(str(procedimiento_codigo).strip())
        if not proc:
            raise ProcedimientoNoEncontrado(
                f"Procedimiento {procedimiento_codigo} no existe en salud_esperanza",
                details={"procedimiento_codigo": procedimiento_codigo},
            )
        afiliado = self._afiliados.get(str(id_afiliado).strip())
        if not afiliado:
            raise AfiliadoNoEncontrado(
                f"Afiliado {id_afiliado} no existe en salud_esperanza",
                details={"id_afiliado": id_afiliado},
            )

        ciu_n = _normalizar(ciudad) if ciudad else None
        items_tmp: list[tuple[Hospital, CopagoResultUnion]] = []
        sin_red = 0

        for h in self._hospitales.values():
            if h.tier_red == Tier.FUERA_DE_RED:
                sin_red += 1
                continue
            if ciu_n and _normalizar(h.ciudad) != ciu_n:
                continue
            if proc.codigo not in h.tarifas:
                continue
            r = self.calcular_copago(afiliado.id_afiliado, h.id, proc.codigo)
            items_tmp.append((h, r))

        def _sort_key(t: tuple[Hospital, CopagoResultUnion]) -> tuple[int, float]:
            h, r = t
            if isinstance(r, CopagoBreakdown):
                return (0, r.copago_estimado)
            return (1, float("inf"))

        items_tmp.sort(key=_sort_key)
        items = [
            ComparacionItem(hospital=h, resultado=r, posicion=i + 1)
            for i, (h, r) in enumerate(items_tmp)
        ]

        cubiertos = [i for i in items if isinstance(i.resultado, CopagoBreakdown)]
        hospital_mas_economico = cubiertos[0].hospital.nombre if cubiertos else None
        ahorro_vs_mas_caro = None
        if len(cubiertos) >= 2:
            ahorro_vs_mas_caro = round(
                cubiertos[-1].resultado.copago_estimado
                - cubiertos[0].resultado.copago_estimado,
                2,
            )

        return ComparacionResult(
            afiliado_id=afiliado.id_afiliado,
            procedimiento_codigo=proc.codigo,
            procedimiento_nombre=proc.nombre,
            ciudad_filtro=ciudad,
            items=items,
            total_evaluados=len(items),
            sin_red_disponibles=sin_red,
            hospital_mas_economico=hospital_mas_economico,
            ahorro_vs_mas_caro=ahorro_vs_mas_caro,
            nota=None if items else "No hay hospitales de su red que realicen este procedimiento.",
        )
