import { Bot, User } from "lucide-react"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { ToolLog } from "@/components/chat/ToolLog"
import { ComparisonView } from "@/components/hospitales/ComparisonView"
import { CopayBreakdown } from "@/components/hospitales/CopayBreakdown"
import { cn } from "@/lib/utils"
import type {
  ChatTurn,
} from "@/stores/chatStore"
import type {
  ComparacionResult,
  CopagoBreakdown,
  NoCubiertoResult,
  ToolCallLog,
} from "@/lib/api/types"

interface Props {
  turn: ChatTurn
}

// Type guards defensivos — el LLM podría devolver tools con shapes inesperados.

function isComparacionResult(value: unknown): value is ComparacionResult {
  if (!value || typeof value !== "object") return false
  const v = value as Record<string, unknown>
  return (
    typeof v.procedimientoNombre === "string" &&
    Array.isArray(v.items)
  )
}

function isCopagoBreakdown(value: unknown): value is CopagoBreakdown {
  if (!value || typeof value !== "object") return false
  const v = value as Record<string, unknown>
  return v.cubierto === true && typeof v.copagoEstimado === "number"
}

function isNoCubierto(value: unknown): value is NoCubiertoResult {
  if (!value || typeof value !== "object") return false
  const v = value as Record<string, unknown>
  return v.cubierto === false && typeof v.detalle === "string"
}

interface RichRender {
  comparacion?: ComparacionResult
  breakdown?: CopagoBreakdown | NoCubiertoResult
}

// El backend devuelve `result` como el payload completo (dict/list/scalar).
// Detectamos qué tool corresponde y mapeamos a tipos del dominio para render rico.
function extractRichRender(log: ToolCallLog[] | undefined): RichRender {
  const out: RichRender = {}
  if (!log) return out

  for (const entry of log) {
    if (entry.name === "comparar_hospitales") {
      if (isComparacionResult(entry.result)) {
        out.comparacion = entry.result
      }
    } else if (entry.name === "calcular_copago") {
      if (isCopagoBreakdown(entry.result) || isNoCubierto(entry.result)) {
        out.breakdown = entry.result
      }
    }
  }
  return out
}

export function ChatMessage({ turn }: Props) {
  const isUser = turn.role === "user"
  const rich = !isUser ? extractRichRender(turn.toolLog) : {}

  return (
    <div
      className={cn(
        "flex gap-3 mb-5",
        isUser ? "flex-row-reverse" : "flex-row",
      )}
    >
      <Avatar className="h-8 w-8 shrink-0">
        <AvatarFallback
          className={cn(
            "text-xs font-semibold",
            isUser
              ? "bg-primary text-primary-foreground"
              : "bg-accent text-accent-foreground",
          )}
        >
          {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
        </AvatarFallback>
      </Avatar>
      <div
        className={cn(
          "flex flex-col gap-2 max-w-[85%] min-w-0",
          isUser ? "items-end" : "items-start",
        )}
      >
        <div
          className={cn(
            "rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap break-words",
            isUser
              ? "bg-primary text-primary-foreground rounded-br-sm"
              : "bg-card border border-border rounded-bl-sm",
          )}
        >
          {turn.content}
        </div>

        {!isUser && rich.comparacion && (
          <div className="w-full">
            <ComparisonView comparacion={rich.comparacion} />
          </div>
        )}

        {!isUser && rich.breakdown && (
          <div className="w-full">
            <CopayBreakdown breakdown={rich.breakdown} />
          </div>
        )}

        {!isUser && turn.toolLog && turn.toolLog.length > 0 && (
          <ToolLog log={turn.toolLog} />
        )}
      </div>
    </div>
  )
}
