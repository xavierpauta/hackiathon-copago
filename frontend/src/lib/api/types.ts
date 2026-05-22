// Mirror de los modelos del backend (camelCase via Pydantic alias_generator).
// TODO: completar en Fase 7 con el resto de los tipos (Hospital, ComparacionResult, etc.).

export type MessageRole = "system" | "user" | "assistant" | "tool"

export interface Branding {
  aseguradoraCodigo: string
  aseguradoraNombre: string
  slogan?: string | null
  colorPrimario: string
  colorAcento: string
  logoUrl?: string | null
}

export interface Message {
  role: MessageRole
  content: string
  toolCalls?: ToolCallRequest[] | null
  toolResults?: ToolCallResult[] | null
}

export interface ToolCallRequest {
  id: string
  name: string
  arguments: Record<string, unknown>
}

export interface ToolCallResult {
  toolCallId: string
  result: unknown
}

export interface ToolCallLog {
  id: string
  name: string
  arguments: Record<string, unknown>
  result?: unknown
  errorMessage?: string | null
}

export interface TriageResult {
  tipoUrgencia: "emergencia_medica" | "crisis_salud_mental" | "sin_urgencia"
  numeroEmergencia?: string | null
  accionRecomendada?: string | null
  mensaje?: string | null
}

export interface ChatRequest {
  idAfiliado?: string | null
  messages: Message[]
}

export interface ChatResponse {
  assistantMessage: string
  toolCallsLog: ToolCallLog[]
  branding?: Branding | null
  triage?: TriageResult | null
  iteraciones: number
}

export type StreamEventType =
  | "branding"
  | "token"
  | "tool_call"
  | "tool_result"
  | "done"
  | "error"

export interface StreamEvent<T = unknown> {
  type: StreamEventType
  data: T
}
