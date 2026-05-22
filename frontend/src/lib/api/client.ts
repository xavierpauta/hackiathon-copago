import axios, { AxiosError } from "axios"
import type { ErrorResponse } from "@/lib/api/types"

const baseURL = import.meta.env.VITE_API_URL ?? "http://localhost:8000"

export const apiClient = axios.create({
  baseURL,
  timeout: 60_000,
  headers: {
    "Content-Type": "application/json",
  },
})

export class ApiError extends Error {
  readonly code: string
  readonly status?: number
  readonly details?: Record<string, unknown>

  constructor(
    code: string,
    message: string,
    status?: number,
    details?: Record<string, unknown>,
  ) {
    super(message)
    this.name = "ApiError"
    this.code = code
    this.status = status
    this.details = details
  }
}

function isErrorResponse(data: unknown): data is ErrorResponse {
  if (!data || typeof data !== "object") return false
  const d = data as Record<string, unknown>
  return typeof d.error === "string" && typeof d.message === "string"
}

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const status = error.response?.status
    const payload = error.response?.data

    if (isErrorResponse(payload)) {
      throw new ApiError(payload.error, payload.message, status, payload.details)
    }

    if (error.code === "ECONNABORTED") {
      throw new ApiError(
        "TIMEOUT",
        "La consulta tardó demasiado. Intenta de nuevo en unos segundos.",
        408,
      )
    }
    if (error.code === "ERR_NETWORK") {
      throw new ApiError(
        "NETWORK",
        "No se pudo conectar al servidor. Verifica tu conexión.",
        0,
      )
    }
    throw new ApiError("UNKNOWN", error.message ?? "Error desconocido", status)
  },
)
