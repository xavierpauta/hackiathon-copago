// Mirror camelCase del backend (Pydantic v2 alias_generator=to_camel).
// El backend usa Decimal en algunos casos: en transit es serializado como number.

export type MessageRole = "system" | "user" | "assistant" | "tool"

export type Tier = "preferente" | "participante" | "fuera_de_red"

export type TipoCopago = "porcentual" | "fijo"

export type TipoAtencion = "ambulatorio" | "hospitalario"

export type TipoUrgencia =
  | "sin_urgencia"
  | "emergencia_medica"
  | "crisis_salud_mental"

export type NoCubiertoMotivo =
  | "exclusion"
  | "carencia"
  | "fuera_de_red"
  | "deducible_insuficiente"
  | "costo_invalido"
  | "error_calculo"
  | "hospital_no_ofrece"

export interface Branding {
  aseguradoraCodigo: string
  aseguradoraNombre: string
  slogan?: string | null
  colorPrimario: string
  colorAcento: string
  logoUrl?: string | null
}

export interface Plan {
  planCodigo: string
  planNombre: string
  aseguradoraCodigo: string
  tipoCopago: TipoCopago
  sumaAsegurada?: number | null
  deducibleAnual?: number | null
  deducibleConsumido?: number | null
  copagoAmbulatorioPct?: number | null
  copagoHospitalarioPct?: number | null
  topeCopagoHospitalario?: number | null
  copagosFijos?: Record<string, number> | null
  ajusteTierParticipante?: number
  coberturaFueraDeRedPct?: number
  carencias?: Record<string, string>
  exclusiones?: string[]
  preexistencias?: string[]
  metadata?: Record<string, unknown>
}

export interface Afiliado {
  idAfiliado: string
  titular: string
  fechaNacimiento?: string | null
  fechaInicioVigencia?: string | null
  ciudad?: string | null
  plan: Plan
  aseguradoraCodigo: string
  metadata?: Record<string, unknown>
}

export interface Hospital {
  id: string
  nombre: string
  ciudad: string
  direccion?: string | null
  telefono?: string | null
  tierRed: Tier
  especialidades: string[]
  tarifas?: Record<string, number>
  tieneEmergencia24h?: boolean
  aceptaIess?: boolean
}

export interface HospitalEnriched {
  hospital: Hospital
  aseguradoraCodigo: string
  aseguradoraNombre: string
}

export interface Procedimiento {
  codigo: string
  nombre: string
  especialidad: string
  tipo: TipoAtencion
  sinonimos?: string[]
  requiereCarencia?: string | null
}

export interface CopagoBreakdown {
  cubierto: true
  afiliadoId: string
  hospitalId: string
  hospitalNombre: string
  procedimientoCodigo: string
  procedimientoNombre: string
  tipoCopagoAplicado: TipoCopago
  tierAplicado: Tier
  tarifaHospital: number
  // porcentual
  deduciblePendiente?: number | null
  deducibleAplicado?: number | null
  porcentajeCopago?: number | null
  topeAplicado?: boolean
  montoTope?: number | null
  // fijo
  copagoFijoBase?: number | null
  ajustePorTier?: number | null
  // común
  copagoEstimado: number
  cubiertoPorSeguro: number
  ahorroVsSinSeguro: number
  advertencias?: string[]
  disclaimer?: string
}

export interface NoCubiertoResult {
  cubierto: false
  afiliadoId: string
  procedimientoCodigo: string
  hospitalId?: string | null
  motivo: NoCubiertoMotivo
  detalle: string
  sugerencia?: string | null
  costoTotalPaciente?: number | null
}

export type CopagoResult = CopagoBreakdown | NoCubiertoResult

export interface ComparacionItem {
  hospital: Hospital
  resultado: CopagoResult
  posicion: number
}

export interface ComparacionResult {
  afiliadoId: string
  procedimientoCodigo: string
  procedimientoNombre: string
  ciudadFiltro?: string | null
  items: ComparacionItem[]
  totalEvaluados: number
  sinRedDisponibles?: number
  hospitalMasEconomico?: string | null
  ahorroVsMasCaro?: number | null
  nota?: string | null
}

export interface TriageResult {
  textoEvaluado: string
  tipoUrgencia: TipoUrgencia
  palabrasClaveDetectadas?: string[]
  accionRecomendada: string
  numeroEmergencia?: string | null
  numerosEmergencia?: string[]
  detalle?: string | null
  horarioAtencion?: string | null
  fallback24h?: string | null
}

export interface ToolCallRequest {
  id: string
  name: string
  arguments: Record<string, unknown>
}

export interface ToolCallResult {
  toolCallId: string
  name: string
  result: Record<string, unknown>
}

export interface Message {
  role: MessageRole
  content?: string | null
  toolCalls?: ToolCallRequest[]
  toolResults?: ToolCallResult[]
}

export interface ToolCallLog {
  name: string
  arguments: Record<string, unknown>
  result: unknown
  durationMs: number
}

export interface ChatRequest {
  idAfiliado?: string | null
  messages: Message[]
  clienteMetadata?: Record<string, unknown>
}

export interface ChatResponse {
  assistantMessage: string
  branding?: Branding | null
  toolCallsLog: ToolCallLog[]
  triage?: TriageResult | null
  fallbackNoStream?: boolean
  iteraciones: number
}

export type StreamEventType =
  | "branding"
  | "token"
  | "tool_call"
  | "tool_result"
  | "done"
  | "error"

export interface StreamEvent<T = Record<string, unknown>> {
  type: StreamEventType
  data: T
}

export interface AffiliateResponse {
  afiliado: Afiliado
  branding: Branding
  aseguradora: {
    codigo: string
    nombre: string
  }
}

export interface SpecialtiesResponse {
  items: string[]
  total: number
}

export interface HospitalsResponse {
  items: HospitalEnriched[]
  total: number
}

export interface ErrorResponse {
  error: string
  message: string
  details?: Record<string, unknown>
  requestId?: string | null
}
