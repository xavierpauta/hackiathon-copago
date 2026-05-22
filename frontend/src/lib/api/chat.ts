import { apiClient } from "@/lib/api/client"
import type { ChatRequest, ChatResponse, StreamEvent } from "@/lib/api/types"

// TODO: implementar en Fase 7
export async function postChat(req: ChatRequest): Promise<ChatResponse> {
  const { data } = await apiClient.post<ChatResponse>("/api/chat", req)
  return data
}

// TODO: implementar en Fase 7 — usa fetch directo para acceder a ReadableStream.
export async function postChatStream(
  _req: ChatRequest,
  _onEvent: (ev: StreamEvent) => void,
): Promise<void> {
  throw new Error("postChatStream: pendiente Fase 7")
}
