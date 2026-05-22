import { useEffect, useRef } from "react"
import { AlertTriangle, Phone, RotateCcw } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Header } from "@/components/layout/Header"
import { Footer } from "@/components/layout/Footer"
import { ChatMessage } from "@/components/chat/ChatMessage"
import { ChatInput } from "@/components/chat/ChatInput"
import { useChatStore } from "@/stores/chatStore"
import { useAfiliadoStore } from "@/stores/afiliadoStore"
import { useChat } from "@/hooks/useChat"

interface DemoAffiliate {
  id: string
  aseguradora: string
  plan: string
}

const DEMO_AFFILIATES: DemoAffiliate[] = [
  { id: "1234567890", aseguradora: "Aseguradora del Sur", plan: "Salud Total 50K" },
  { id: "2345678901", aseguradora: "Aseguradora del Sur", plan: "Esencial 30K" },
  { id: "3456789012", aseguradora: "Aseguradora del Sur", plan: "Élite 150K" },
  { id: "9876543210", aseguradora: "Salud Esperanza", plan: "Plan Básico" },
  { id: "8888888888", aseguradora: "Salud Esperanza", plan: "Plan Completo" },
]

const SUGGESTED_PROMPTS = [
  {
    label: "Me duele la rodilla hace una semana",
    text: "Me duele la rodilla desde hace una semana, ¿qué especialidad necesito?",
  },
  {
    label: "Necesito operarme la vesícula",
    text: "Tengo cálculos en la vesícula y el médico me dijo que necesito operarme. ¿Cuánto me costaría?",
  },
  {
    label: "Dolor de pecho fuerte (emergencia)",
    text: "Tengo dolor de pecho fuerte y me cuesta respirar",
  },
]

export function Home() {
  const turns = useChatStore((s) => s.turns)
  const isLoading = useChatStore((s) => s.isLoading)
  const triage = useChatStore((s) => s.triage)
  const resetChat = useChatStore((s) => s.reset)

  const afiliado = useAfiliadoStore((s) => s.afiliado)
  const aseguradora = useAfiliadoStore((s) => s.aseguradora)
  const clearAfiliado = useAfiliadoStore((s) => s.clear)

  const { sendMessage } = useChat()

  const scrollAnchorRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    scrollAnchorRef.current?.scrollIntoView({ behavior: "smooth", block: "end" })
  }, [turns.length, isLoading])

  const handleNewChat = () => {
    resetChat()
  }

  const handleSelectDemoId = (id: string) => {
    sendMessage(`Mi número de afiliado es ${id}`)
  }

  const isEmergencia =
    triage?.tipoUrgencia === "emergencia_medica" ||
    triage?.tipoUrgencia === "crisis_salud_mental"

  return (
    <div className="min-h-screen flex flex-col bg-background">
      <Header />

      <main className="flex-1 max-w-6xl mx-auto w-full p-3 md:p-6 grid grid-cols-1 md:grid-cols-[1fr_300px] gap-4 md:gap-6">
        <Card className="flex flex-col p-0 overflow-hidden h-[calc(100vh-260px)] md:h-[calc(100vh-220px)] gap-0">
          {isEmergencia && triage && (
            <div className="bg-destructive text-destructive-foreground px-4 py-3 flex items-start gap-3">
              <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" aria-hidden />
              <div className="flex-1 min-w-0">
                <p className="font-semibold text-sm">{triage.accionRecomendada}</p>
                {triage.numeroEmergencia && (
                  <p className="text-xs mt-1 flex items-center gap-1">
                    <Phone className="h-3 w-3" aria-hidden />
                    {triage.numeroEmergencia}
                    {triage.fallback24h && ` · respaldo 24/7: ${triage.fallback24h}`}
                  </p>
                )}
              </div>
            </div>
          )}

          <ScrollArea className="flex-1 px-4 py-4">
            {turns.length === 0 ? (
              <div className="flex flex-col items-center justify-center min-h-[300px] text-center py-12">
                <h2 className="text-xl font-semibold mb-2">
                  ¿En qué puedo ayudarte?
                </h2>
                <p className="text-sm text-muted-foreground max-w-md mb-6">
                  Contame tu síntoma o el procedimiento que te indicaron y te
                  ayudo a entender cuánto te costaría en tu red de hospitales.
                </p>
                <div className="grid gap-2 w-full max-w-md">
                  {SUGGESTED_PROMPTS.map((p) => {
                    const isUrgent = p.label.toLowerCase().includes("emergencia")
                    return (
                      <button
                        key={p.label}
                        type="button"
                        onClick={() => sendMessage(p.text)}
                        disabled={isLoading}
                        className={
                          isUrgent
                            ? "text-left text-sm p-3 rounded-lg border border-destructive/40 hover:bg-destructive/10 transition-colors disabled:opacity-50"
                            : "text-left text-sm p-3 rounded-lg border border-border hover:bg-muted/50 transition-colors disabled:opacity-50"
                        }
                      >
                        {p.label}
                      </button>
                    )
                  })}
                </div>
              </div>
            ) : (
              <>
                {turns.map((turn) => (
                  <ChatMessage key={turn.id} turn={turn} />
                ))}
                {isLoading && (
                  <div className="flex gap-3 mb-4">
                    <div className="h-8 w-8 rounded-full bg-accent/30 animate-pulse shrink-0" />
                    <div className="rounded-2xl px-4 py-2.5 bg-muted text-sm text-muted-foreground inline-flex items-center gap-1">
                      <span className="h-1.5 w-1.5 rounded-full bg-current animate-pulse" />
                      <span
                        className="h-1.5 w-1.5 rounded-full bg-current animate-pulse"
                        style={{ animationDelay: "150ms" }}
                      />
                      <span
                        className="h-1.5 w-1.5 rounded-full bg-current animate-pulse"
                        style={{ animationDelay: "300ms" }}
                      />
                      <span className="ml-2">Analizando…</span>
                    </div>
                  </div>
                )}
                <div ref={scrollAnchorRef} />
              </>
            )}
          </ScrollArea>

          <div className="border-t border-border p-3 bg-card">
            <ChatInput onSend={sendMessage} isLoading={isLoading} />
          </div>
        </Card>

        <aside className="space-y-3 md:space-y-4">
          {afiliado && aseguradora ? (
            <Card className="py-4 gap-2">
              <div className="px-4">
                <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">
                  Afiliado activo
                </div>
                <p className="font-semibold text-sm leading-tight">
                  {afiliado.titular}
                </p>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {aseguradora.nombre}
                </p>
                <Badge variant="secondary" className="mt-2 text-[10px]">
                  {afiliado.plan.planNombre}
                </Badge>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={clearAfiliado}
                  className="mt-3 w-full text-xs"
                >
                  Cambiar afiliado
                </Button>
              </div>
            </Card>
          ) : (
            <Card className="py-4 gap-2">
              <div className="px-4">
                <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-2">
                  IDs de demostración
                </div>
                <div className="space-y-1">
                  {DEMO_AFFILIATES.map((a) => (
                    <button
                      key={a.id}
                      type="button"
                      onClick={() => handleSelectDemoId(a.id)}
                      disabled={isLoading}
                      className="w-full text-left p-2 rounded-md hover:bg-muted/50 transition-colors disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/50"
                    >
                      <code className="text-xs font-mono">{a.id}</code>
                      <p className="text-[11px] text-muted-foreground mt-0.5 leading-tight">
                        {a.aseguradora} · {a.plan}
                      </p>
                    </button>
                  ))}
                </div>
              </div>
            </Card>
          )}

          <Button
            variant="outline"
            onClick={handleNewChat}
            className="w-full"
            disabled={turns.length === 0 && !triage}
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden />
            Nueva conversación
          </Button>

          <Card className="py-3 gap-1 bg-muted/30">
            <div className="px-4">
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground mb-1">
                Tip
              </p>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Probá preguntar:{" "}
                <em>
                  "¿Cuánto pago si me opero la vesícula con mi afiliado 1234567890?"
                </em>
              </p>
            </div>
          </Card>
        </aside>
      </main>

      <Footer />
    </div>
  )
}
