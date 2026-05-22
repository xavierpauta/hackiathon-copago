import { useMutation } from "@tanstack/react-query"
import { toast } from "sonner"
import { ApiError } from "@/lib/api/client"
import { postChat } from "@/lib/api/chat"
import { useChatStore } from "@/stores/chatStore"
import { useAfiliadoStore } from "@/stores/afiliadoStore"
import type { ChatRequest } from "@/lib/api/types"

export function useChat() {
  const addUserTurn = useChatStore((s) => s.addUserTurn)
  const addAssistantTurn = useChatStore((s) => s.addAssistantTurn)
  const setLoading = useChatStore((s) => s.setLoading)
  const setBranding = useChatStore((s) => s.setBranding)
  const setTriage = useChatStore((s) => s.setTriage)
  const getMessagesForApi = useChatStore((s) => s.getMessagesForApi)

  const idAfiliado = useAfiliadoStore((s) => s.idAfiliado)

  const mutation = useMutation({
    mutationFn: async (userMessage: string) => {
      addUserTurn(userMessage)
      setLoading(true)

      // Construir mensajes con el nuevo turno YA agregado.
      const historial = getMessagesForApi()
      const req: ChatRequest = {
        idAfiliado: idAfiliado || undefined,
        messages: historial,
      }
      return await postChat(req)
    },
    onSuccess: (response) => {
      if (response.branding) {
        setBranding(response.branding)
      }
      if (response.triage) {
        setTriage(response.triage)
      }
      addAssistantTurn(response.assistantMessage, {
        toolLog: response.toolCallsLog,
        triage: response.triage,
      })
      setLoading(false)
    },
    onError: (error: Error) => {
      setLoading(false)
      if (error instanceof ApiError) {
        toast.error(error.message, {
          description: error.code !== "UNKNOWN" ? `(${error.code})` : undefined,
        })
        addAssistantTurn(
          `Disculpá, tuve un problema procesando tu consulta: ${error.message}`,
        )
      } else {
        toast.error("Error inesperado", { description: error.message })
        addAssistantTurn(
          "Disculpá, tuve un problema procesando tu consulta. Intenta de nuevo.",
        )
      }
    },
  })

  return {
    sendMessage: (text: string) => {
      const trimmed = text.trim()
      if (!trimmed) return
      mutation.mutate(trimmed)
    },
    isLoading: mutation.isPending,
  }
}
