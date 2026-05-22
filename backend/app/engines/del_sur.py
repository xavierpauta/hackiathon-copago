"""AseguradoraDelSurEngine — implementación porcentual.

Carga JSONs al __init__, no toca disco en runtime. Cálculo:
  base = max(0, tarifa - deducible_disponible)
  copago_pct = base * pct
  copago = min(copago_pct, tope_hospitalario)   (solo si hospitalario)
  ajuste por tier PARTICIPANTE multiplica copago final.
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

_DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "del_sur"


def _normalizar(texto: str) -> str:
    t = (texto or "").lower().strip()
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c))


def _load_json(name: str) -> dict:
    with (_DATA_DIR / name).open("r", encoding="utf-8") as f:
        return json.load(f)


class AseguradoraDelSurEngine(InsuranceEngine):
    nombre = "Aseguradora del Sur"
    codigo = "del_sur"

    def __init__(self) -> None:
        self.branding = Branding(
            aseguradora_codigo="del_sur",
            aseguradora_nombre="Aseguradora del Sur",
            slogan="Generamos bienestar y tranquilidad",
            color_primario="#0F4C81",
            color_acento="#F58220",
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
    # API InsuranceEngine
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

        # PREFERENTE antes que PARTICIPANTE
        out.sort(key=lambda h: (0 if h.tier_red == Tier.PREFERENTE else 1, h.nombre))
        return out

    def buscar_procedimiento(self, codigo_o_alias: str) -> Procedimiento | None:
        if not codigo_o_alias:
            return None
        q = _normalizar(codigo_o_alias)

        # 1. match exacto por código
        for p in self._procedimientos.values():
            if _normalizar(p.codigo) == q:
                return p

        # 2. match por sinónimos / nombre (substring)
        matches: list[Procedimiento] = []
        for p in self._procedimientos.values():
            haystack = [p.codigo, p.nombre, *p.sinonimos]
            if any(q in _normalizar(h) for h in haystack):
                matches.append(p)
        if matches:
            matches.sort(key=lambda p: p.codigo)
            return matches[0]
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
                f"Afiliado {id_afiliado} no existe en del_sur",
                details={"id_afiliado": id_afiliado},
            )
        hospital = self._hospitales.get(str(hospital_id).strip())
        if not hospital:
            raise HospitalNoEncontrado(
                f"Hospital {hospital_id} no existe en del_sur",
                details={"hospital_id": hospital_id},
            )
        proc = self._procedimientos.get(str(procedimiento_codigo).strip())
        if not proc:
            raise ProcedimientoNoEncontrado(
                f"Procedimiento {procedimiento_codigo} no existe en del_sur",
                details={"procedimiento_codigo": procedimiento_codigo},
            )

        plan = afiliado.plan

        # 1. Hospital fuera de red — sin cobertura si pct=0
        if hospital.tier_red == Tier.FUERA_DE_RED and plan.cobertura_fuera_de_red_pct == 0:
            return NoCubiertoResult(
                afiliado_id=afiliado.id_afiliado,
                procedimiento_codigo=proc.codigo,
                hospital_id=hospital.id,
                motivo=NoCubiertoMotivo.FUERA_DE_RED,
                detalle=f"{hospital.nombre} está fuera de la red de su plan {plan.plan_nombre}.",
                sugerencia="Elija un hospital PREFERENTE o PARTICIPANTE de su red.",
            )

        # 2. Hospital no realiza el procedimiento
        if proc.codigo not in hospital.tarifas:
            return NoCubiertoResult(
                afiliado_id=afiliado.id_afiliado,
                procedimiento_codigo=proc.codigo,
                hospital_id=hospital.id,
                motivo=NoCubiertoMotivo.HOSPITAL_NO_OFRECE,
                detalle=f"{hospital.nombre} no realiza {proc.nombre}.",
                sugerencia="Pruebe con otro hospital de la red.",
            )

        # 3. Exclusiones (por procedimiento o por especialidad)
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

        # 4. Carencias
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
                            f"{proc.nombre} aún no está cubierto en su plan {plan.plan_nombre}."
                        ),
                        sugerencia=f"Su cobertura para {clave} inicia el {fecha_str}.",
                    )

        # 5. Cálculo porcentual
        try:
            tarifa = float(hospital.tarifas[proc.codigo])
            if tarifa <= 0:
                return NoCubiertoResult(
                    afiliado_id=afiliado.id_afiliado,
                    procedimiento_codigo=proc.codigo,
                    hospital_id=hospital.id,
                    motivo=NoCubiertoMotivo.COSTO_INVALIDO,
                    detalle="Costo inválido en tarifa del hospital.",
                    sugerencia="Consulte directamente con el hospital.",
                )

            es_hospitalario = proc.tipo == TipoAtencion.HOSPITALARIO
            ded_anual = plan.deducible_anual or 0.0
            ded_consumido = plan.deducible_consumido or 0.0
            ded_disponible = max(0.0, ded_anual - ded_consumido)

            ded_aplicado = min(ded_disponible, tarifa)
            base = tarifa - ded_aplicado

            pct = plan.copago_hospitalario_pct if es_hospitalario else plan.copago_ambulatorio_pct
            pct = pct or 0.0

            copago_pct = round(base * pct, 2)

            tope_aplicado = False
            monto_tope = plan.tope_copago_hospitalario
            if es_hospitalario and monto_tope is not None and copago_pct > monto_tope:
                copago_pct = float(monto_tope)
                tope_aplicado = True

            # Ajuste por tier (PARTICIPANTE multiplica el copago, no la cobertura)
            ajuste = 1.0
            if hospital.tier_red == Tier.PARTICIPANTE:
                ajuste = plan.ajuste_tier_participante

            copago_estimado = round((ded_aplicado + copago_pct) * ajuste, 2)
            cubierto_seguro = round(max(0.0, tarifa - copago_estimado), 2)
            ahorro = round(max(0.0, tarifa - copago_estimado), 2)

            advertencias: list[str] = []
            if ded_aplicado > 0:
                advertencias.append(
                    f"Se aplica deducible pendiente de ${ded_aplicado:.2f}."
                )
            if tope_aplicado:
                advertencias.append(
                    f"Se aplicó tope hospitalario de ${monto_tope:.2f}."
                )
            if hospital.tier_red == Tier.PARTICIPANTE:
                advertencias.append(
                    f"Hospital PARTICIPANTE: copago ajustado x{ajuste:.1f}."
                )

            return CopagoBreakdown(
                afiliado_id=afiliado.id_afiliado,
                hospital_id=hospital.id,
                hospital_nombre=hospital.nombre,
                procedimiento_codigo=proc.codigo,
                procedimiento_nombre=proc.nombre,
                tipo_copago_aplicado=TipoCopago.PORCENTUAL,
                tier_aplicado=hospital.tier_red,
                tarifa_hospital=tarifa,
                deducible_pendiente=ded_disponible,
                deducible_aplicado=ded_aplicado,
                porcentaje_copago=pct,
                tope_aplicado=tope_aplicado,
                monto_tope=monto_tope,
                ajuste_por_tier=ajuste,
                copago_estimado=copago_estimado,
                cubierto_por_seguro=cubierto_seguro,
                ahorro_vs_sin_seguro=ahorro,
                advertencias=advertencias,
            )
        except Exception as exc:  # safety net: jamás propagar ZeroDivision/NaN al runner
            return NoCubiertoResult(
                afiliado_id=afiliado.id_afiliado,
                procedimiento_codigo=proc.codigo,
                hospital_id=hospital.id,
                motivo=NoCubiertoMotivo.ERROR_CALCULO,
                detalle=f"Error inesperado en cálculo: {exc}",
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
                f"Procedimiento {procedimiento_codigo} no existe en del_sur",
                details={"procedimiento_codigo": procedimiento_codigo},
            )
        afiliado = self._afiliados.get(str(id_afiliado).strip())
        if not afiliado:
            raise AfiliadoNoEncontrado(
                f"Afiliado {id_afiliado} no existe en del_sur",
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
        hospital_mas_economico = (
            cubiertos[0].hospital.nombre if cubiertos else None
        )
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
