import { useState } from "react"
import { ChevronDown, ChevronRight, Wrench } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"
import type { ToolCallLog } from "@/lib/api/types"

interface Props {
  log: ToolCallLog[]
  className?: string
}

export function ToolLog({ log, className }: Props) {
  const [open, setOpen] = useState(false)

  if (!log || log.length === 0) return null

  return (
    <div className={cn("mt-2 w-full", className)}>
      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/50 rounded px-1 py-0.5"
        aria-expanded={open}
        aria-controls="tool-log-content"
      >
        {open ? (
          <ChevronDown className="h-3 w-3" aria-hidden />
        ) : (
          <ChevronRight className="h-3 w-3" aria-hidden />
        )}
        <Wrench className="h-3 w-3" aria-hidden />
        <span>
          {log.length} herramienta{log.length === 1 ? "" : "s"} invocada
          {log.length === 1 ? "" : "s"}
        </span>
      </button>

      {open && (
        <div
          id="tool-log-content"
          className="mt-2 space-y-2 border-l-2 border-border pl-3"
        >
          {log.map((entry, i) => (
            <div key={`${entry.name}-${i}`} className="text-xs">
              <div className="flex items-center gap-2 mb-1">
                <Badge variant="secondary" className="font-mono text-[10px]">
                  {entry.name}
                </Badge>
                <span className="text-muted-foreground">{entry.durationMs}ms</span>
              </div>
              {entry.result !== null && entry.result !== undefined && (
                <pre className="bg-muted text-muted-foreground rounded p-2 overflow-x-auto text-[10px] max-h-40 whitespace-pre-wrap break-words">
                  {typeof entry.result === "string"
                    ? entry.result
                    : JSON.stringify(entry.result, null, 2)}
                </pre>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
