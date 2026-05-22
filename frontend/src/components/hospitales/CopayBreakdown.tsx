import { Card } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Separator } from "@/components/ui/separator"
import {
  formatPercent,
  formatTier,
  formatUsd,
  tierBadgeVariant,
} from "@/lib/utils"
import type { CopagoBreakdown, NoCubiertoResult } from "@/lib/api/types"

interface Props {
  breakdown: CopagoBreakdown | NoCubiertoResult
}

export function CopayBreakdown({ breakdown }: Props) {
  if (!breakdown.cubierto) {
    return (
      <Card className="py-4 gap-2 border-destructive/40 bg-destructive/5">
        <div className="px-4 space-y-1">
          <div className="flex items-center gap-2">
            <Badge variant="destructive" className="text-[10px]">
              No cubierto
            </Badge>
            <span className="text-xs text-muted-foreground">
              {breakdown.motivo.replace(/_/g, " ")}
            </span>
          </div>
          <p className="text-sm">{breakdown.detalle}</p>
          {breakdown.sugerencia && (
            <p className="text-xs text-muted-foreground">{breakdown.sugerencia}</p>
          )}
        </div>
      </Card>
    )
  }

  const esPorcentual = breakdown.tipoCopagoAplicado === "porcentual"

  return (
    <Card className="py-4 gap-3 border-accent/30 bg-card">
      <div className="px-4">
        <div className="flex items-baseline justify-between mb-1">
          <div>
            <h4 className="font-semibold text-sm">
              {breakdown.procedimientoNombre}
            </h4>
            <p className="text-xs text-muted-foreground">
              {breakdown.hospitalNombre}
            </p>
          </div>
          <Badge variant={tierBadgeVariant(breakdown.tierAplicado)} className="text-[10px]">
            {formatTier(breakdown.tierAplicado)}
          </Badge>
        </div>

        <Separator className="my-3" />

        <dl className="grid grid-cols-2 gap-y-1.5 text-xs">
          <dt className="text-muted-foreground">Tarifa hospital</dt>
          <dd className="text-right tabular-nums line-through text-muted-foreground/70">
            {formatUsd(breakdown.tarifaHospital)}
          </dd>

          {esPorcentual && breakdown.deducibleAplicado != null && (
            <>
              <dt className="text-muted-foreground">Deducible aplicado</dt>
              <dd className="text-right tabular-nums">
                {formatUsd(breakdown.deducibleAplicado)}
              </dd>
            </>
          )}

          {esPorcentual && breakdown.porcentajeCopago != null && (
            <>
              <dt className="text-muted-foreground">Copago</dt>
              <dd className="text-right tabular-nums">
                {formatPercent(breakdown.porcentajeCopago)}
              </dd>
            </>
          )}

          {esPorcentual && breakdown.topeAplicado && breakdown.montoTope != null && (
            <>
              <dt className="text-muted-foreground">Tope aplicado</dt>
              <dd className="text-right tabular-nums">
                {formatUsd(breakdown.montoTope)}
              </dd>
            </>
          )}

          {!esPorcentual && breakdown.copagoFijoBase != null && (
            <>
              <dt className="text-muted-foreground">Copago base fijo</dt>
              <dd className="text-right tabular-nums">
                {formatUsd(breakdown.copagoFijoBase)}
              </dd>
            </>
          )}

          {!esPorcentual && breakdown.ajustePorTier != null && breakdown.ajustePorTier !== 1 && (
            <>
              <dt className="text-muted-foreground">Ajuste por tier</dt>
              <dd className="text-right tabular-nums">
                × {breakdown.ajustePorTier.toFixed(2)}
              </dd>
            </>
          )}

          <dt className="text-muted-foreground">Cubre tu seguro</dt>
          <dd className="text-right tabular-nums text-foreground">
            {formatUsd(breakdown.cubiertoPorSeguro)}
          </dd>
        </dl>

        <Separator className="my-3" />

        <div className="flex items-baseline justify-between">
          <span className="text-xs uppercase tracking-wider text-muted-foreground">
            Total que pagás
          </span>
          <span className="text-2xl font-bold tabular-nums text-accent">
            {formatUsd(breakdown.copagoEstimado)}
          </span>
        </div>

        {breakdown.ahorroVsSinSeguro > 0 && (
          <p className="text-xs text-muted-foreground mt-1 text-right">
            Ahorrás{" "}
            <span className="text-foreground font-semibold tabular-nums">
              {formatUsd(breakdown.ahorroVsSinSeguro)}
            </span>{" "}
            vs sin seguro
          </p>
        )}

        {breakdown.advertencias && breakdown.advertencias.length > 0 && (
          <ul className="mt-3 space-y-1">
            {breakdown.advertencias.map((adv, i) => (
              <li
                key={i}
                className="text-xs text-muted-foreground bg-muted/50 rounded px-2 py-1"
              >
                {adv}
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  )
}
