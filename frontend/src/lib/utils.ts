import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"
import type { Tier } from "@/lib/api/types"

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}

const USD_FORMATTER = new Intl.NumberFormat("es-EC", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

export function formatUsd(amount: number | null | undefined): string {
  if (amount == null || Number.isNaN(amount)) return "—"
  return USD_FORMATTER.format(amount)
}

export function formatTier(tier: Tier): string {
  switch (tier) {
    case "preferente":
      return "Preferente"
    case "participante":
      return "Participante"
    case "fuera_de_red":
      return "Fuera de red"
  }
}

export function tierBadgeVariant(
  tier: Tier,
): "default" | "secondary" | "destructive" | "outline" {
  switch (tier) {
    case "preferente":
      return "default"
    case "participante":
      return "secondary"
    case "fuera_de_red":
      return "destructive"
  }
}

export function formatPercent(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—"
  return `${(value * 100).toFixed(0)}%`
}
