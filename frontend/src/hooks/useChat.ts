// TODO: implementar en Fase 7 — combina chatStore + afiliadoStore + postChatStream.
export function useChat(): { send: (text: string) => Promise<void>; reset: () => void } {
  return {
    send: async () => {
      throw new Error("useChat: pendiente Fase 7")
    },
    reset: () => {},
  }
}
