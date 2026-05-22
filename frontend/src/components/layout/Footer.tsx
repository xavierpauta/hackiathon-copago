import { Separator } from "@/components/ui/separator"

const SPONSORS = [
  "Aseguradora del Sur",
  "Notion",
  "AWS",
  "Aranas",
  "TD Synnex",
  "CityTech",
]

export function Footer() {
  return (
    <footer className="border-t border-border mt-8 bg-muted/30">
      <div className="max-w-6xl mx-auto px-4 py-6 space-y-4">
        <p className="text-xs text-muted-foreground text-center max-w-2xl mx-auto">
          Esta es una orientación informativa basada en datos ficticios.{" "}
          <strong className="text-foreground">
            No constituye diagnóstico médico ni cotización vinculante.
          </strong>{" "}
          Consultá con tu aseguradora antes de tomar decisiones.
        </p>
        <Separator />
        <div className="flex flex-col items-center gap-2">
          <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
            Sponsors hackIAthon Viamatica
          </span>
          <div className="flex flex-wrap justify-center gap-x-4 gap-y-1 text-xs">
            {SPONSORS.map((s) => (
              <span key={s} className="text-muted-foreground">
                {s}
              </span>
            ))}
          </div>
        </div>
      </div>
    </footer>
  )
}
