import { MapPin } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Card } from "@/components/ui/card"
import { cn, formatTier, tierBadgeVariant } from "@/lib/utils"
import type { Hospital } from "@/lib/api/types"

interface Props {
  hospital: Hospital
  highlight?: boolean
  rightSlot?: React.ReactNode
  className?: string
}

export function HospitalCard({ hospital, highlight, rightSlot, className }: Props) {
  return (
    <Card
      className={cn(
        "py-3 gap-2 border transition-colors",
        highlight
          ? "border-accent ring-2 ring-accent/30 bg-accent/5"
          : "border-border",
        className,
      )}
    >
      <div className="px-4 flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="font-semibold text-sm truncate">{hospital.nombre}</h4>
            <Badge variant={tierBadgeVariant(hospital.tierRed)} className="text-[10px]">
              {formatTier(hospital.tierRed)}
            </Badge>
          </div>
          <div className="flex items-center gap-1 mt-1 text-xs text-muted-foreground">
            <MapPin className="h-3 w-3" aria-hidden />
            <span>{hospital.ciudad}</span>
            {hospital.especialidades.length > 0 && (
              <span className="text-muted-foreground/70">
                {" · "}
                {hospital.especialidades.slice(0, 3).join(", ")}
                {hospital.especialidades.length > 3 && "…"}
              </span>
            )}
          </div>
        </div>
        {rightSlot && <div className="shrink-0">{rightSlot}</div>}
      </div>
    </Card>
  )
}
