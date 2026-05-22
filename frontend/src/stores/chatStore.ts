import { create } from "zustand"
import type {
  Branding,
  Message,
  ToolCallLog,
  TriageResult,
} from "@/lib/api/types"

// TODO: implementar acciones reales en Fase 7
interface ChatState {
  messages: Message[]
  isStreaming: boolean
  toolLog: ToolCallLog[]
  branding: Branding | null
  triage: TriageResult | null
  reset: () => void
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  isStreaming: false,
  toolLog: [],
  branding: null,
  triage: null,
  reset: () =>
    set({
      messages: [],
      isStreaming: false,
      toolLog: [],
      branding: null,
      triage: null,
    }),
}))
