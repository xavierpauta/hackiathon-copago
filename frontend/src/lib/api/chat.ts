import { apiClient } from "@/lib/api/client"
import type {
  AffiliateResponse,
  ChatRequest,
  ChatResponse,
  HospitalsResponse,
  SpecialtiesResponse,
} from "@/lib/api/types"

export async function postChat(req: ChatRequest): Promise<ChatResponse> {
  const { data } = await apiClient.post<ChatResponse>("/api/chat", req)
  return data
}

export async function getAffiliate(id: string): Promise<AffiliateResponse> {
  const { data } = await apiClient.get<AffiliateResponse>(`/api/affiliates/${id}`)
  return data
}

export async function getSpecialties(): Promise<SpecialtiesResponse> {
  const { data } = await apiClient.get<SpecialtiesResponse>(
    "/api/catalog/specialties",
  )
  return data
}

export async function getHospitals(params?: {
  ciudad?: string
  especialidad?: string
  aseguradora?: string
}): Promise<HospitalsResponse> {
  const { data } = await apiClient.get<HospitalsResponse>(
    "/api/catalog/hospitals",
    { params },
  )
  return data
}
