import { create } from "zustand"
import type {
  Branding,
  ToolCallLog,
  TriageResult,
} from "@/lib/api/types"

export interface ChatTurn {
  id: string
  role: "user" | "assistant"
  content: string
  timestamp: number
  toolLog?: ToolCallLog[]
  triage?: TriageResult | null
}

interface ChatState {
  turns: ChatTurn[]
  isLoading: boolean
  branding: Branding | null
  triage: TriageResult | null
  addUserTurn: (content: string) => void
  addAssistantTurn: (
    content: string,
    extras?: { toolLog?: ToolCallLog[]; triage?: TriageResult | null },
  ) => void
  setLoading: (loading: boolean) => void
  setBranding: (branding: Branding | null) => void
  setTriage: (triage: TriageResult | null) => void
  reset: () => void
  getMessagesForApi: () => Array<{ role: "user" | "assistant"; content: string }>
}

export const useChatStore = create<ChatState>((set, get) => ({
  turns: [],
  isLoading: false,
  branding: null,
  triage: null,
  addUserTurn: (content) =>
    set((s) => ({
      turns: [
        ...s.turns,
        {
          id: crypto.randomUUID(),
          role: "user",
          content,
          timestamp: Date.now(),
        },
      ],
    })),
  addAssistantTurn: (content, extras) =>
    set((s) => ({
      turns: [
        ...s.turns,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content,
          timestamp: Date.now(),
          toolLog: extras?.toolLog,
          triage: extras?.triage ?? null,
        },
      ],
    })),
  setLoading: (loading) => set({ isLoading: loading }),
  setBranding: (branding) => set({ branding }),
  setTriage: (triage) => set({ triage }),
  reset: () =>
    set({
      turns: [],
      isLoading: false,
      branding: null,
      triage: null,
    }),
  getMessagesForApi: () =>
    get().turns.map((t) => ({ role: t.role, content: t.content })),
}))
