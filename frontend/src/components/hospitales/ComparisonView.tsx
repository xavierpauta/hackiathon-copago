import { Sparkles, TrendingDown } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { HospitalCard } from "@/components/hospitales/HospitalCard"
import { formatUsd } from "@/lib/utils"
import type { ComparacionResult } from "@/lib/api/types"

interface Props {
  comparacion: ComparacionResult
}

export function ComparisonView({ comparacion }: Props) {
  const items = comparacion.items ?? []
  if (items.length === 0) {
    return (
      <div className="text-xs text-muted-foreground italic">
        Sin hospitales disponibles para este procedimiento.
      </div>
    )
  }

  const masEconomicoId = comparacion.hospitalMasEconomico

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-muted-foreground">
        <Sparkles className="h-3 w-3" aria-hidden />
        Comparación · {comparacion.procedimientoNombre}
      </div>

      {items.map((item) => {
        const cubierto = item.resultado.cubierto
        const copago = cubierto ? item.resultado.copagoEstimado : null
        const esMasEconomico =
          cubierto && masEconomicoId === item.hospital.nombre

        return (
          <HospitalCard
            key={item.hospital.id}
            hospital={item.hospital}
            highlight={esMasEconomico}
            rightSlot={
              <div className="text-right">
                {cubierto && copago != null ? (
                  <>
                    <div className="text-lg font-bold tabular-nums text-accent">
                      {formatUsd(copago)}
                    </div>
                    {esMasEconomico && (
                      <Badge className="mt-1 bg-accent text-accent-foreground text-[10px]">
                        Más económico
                      </Badge>
                    )}
                  </>
                ) : (
                  <Badge variant="destructive" className="text-[10px]">
                    No cubierto
                  </Badge>
                )}
              </div>
            }
          />
        )
      })}

      {comparacion.ahorroVsMasCaro != null && comparacion.ahorroVsMasCaro > 0 && (
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground pt-1">
          <TrendingDown className="h-3 w-3 text-accent" aria-hidden />
          <span>
            Ahorrás hasta{" "}
            <span className="text-foreground font-semibold tabular-nums">
              {formatUsd(comparacion.ahorroVsMasCaro)}
            </span>{" "}
            eligiendo el más económico
          </span>
        </div>
      )}
    </div>
  )
}
