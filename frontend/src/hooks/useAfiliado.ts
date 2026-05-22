import { useEffect } from "react"
import { useQuery } from "@tanstack/react-query"
import { getAffiliate } from "@/lib/api/chat"
import { useAfiliadoStore } from "@/stores/afiliadoStore"

const AFFILIATE_ID_REGEX = /^\d{10}$/

export function useAfiliado(id: string | null | undefined) {
  const setAfiliado = useAfiliadoStore((s) => s.setAfiliado)

  const query = useQuery({
    queryKey: ["affiliate", id],
    queryFn: () => getAffiliate(id as string),
    enabled: !!id && AFFILIATE_ID_REGEX.test(id),
    retry: false,
    staleTime: 5 * 60 * 1000,
  })

  useEffect(() => {
    if (query.data) {
      setAfiliado(query.data.afiliado, query.data.aseguradora, query.data.branding)
    }
  }, [query.data, setAfiliado])

  return query
}
