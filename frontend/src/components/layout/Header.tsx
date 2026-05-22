import { Stethoscope } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { useAfiliadoStore } from "@/stores/afiliadoStore"
import { useChatStore } from "@/stores/chatStore"

export function Header() {
  // Branding del chat tiene prioridad (lo emite el backend). Si no, el del afiliado persistido.
  const chatBranding = useChatStore((s) => s.branding)
  const afiliadoBranding = useAfiliadoStore((s) => s.branding)
  const branding = chatBranding ?? afiliadoBranding

  return (
    <header className="border-b border-border bg-card/70 backdrop-blur sticky top-0 z-20">
      <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div
            className="h-10 w-10 rounded-xl flex items-center justify-center shrink-0"
            style={
              branding
                ? {
                    background: `linear-gradient(135deg, ${branding.colorPrimario}, ${branding.colorAcento})`,
                  }
                : undefined
            }
          >
            <div
              className="h-10 w-10 rounded-xl flex items-center justify-center bg-gradient-to-br from-primary to-accent"
              style={branding ? { background: "transparent" } : undefined}
            >
              <Stethoscope className="h-5 w-5 text-primary-foreground" />
            </div>
          </div>
          <div className="min-w-0">
            <h1 className="text-base sm:text-lg font-bold leading-tight truncate">
              CopagoBot
            </h1>
            <p className="text-xs text-muted-foreground truncate">
              Estimador agéntico de copago
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {branding && (
            <Badge
              variant="outline"
              className="hidden sm:inline-flex border-2"
              style={{
                borderColor: branding.colorPrimario,
                color: branding.colorPrimario,
              }}
            >
              {branding.aseguradoraNombre}
            </Badge>
          )}
          <span className="text-[10px] uppercase tracking-wider text-muted-foreground hidden md:inline">
            hackIAthon 2026
          </span>
        </div>
      </div>
    </header>
  )
}
