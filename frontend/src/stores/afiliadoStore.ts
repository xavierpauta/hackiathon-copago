import { create } from "zustand"
import { createJSONStorage, persist } from "zustand/middleware"
import type { Afiliado, Branding } from "@/lib/api/types"

export interface AseguradoraMini {
  codigo: string
  nombre: string
}

interface AfiliadoState {
  idAfiliado: string
  afiliado: Afiliado | null
  aseguradora: AseguradoraMini | null
  branding: Branding | null
  setIdAfiliado: (id: string) => void
  setAfiliado: (
    afiliado: Afiliado,
    aseguradora: AseguradoraMini,
    branding: Branding,
  ) => void
  clear: () => void
}

export const useAfiliadoStore = create<AfiliadoState>()(
  persist(
    (set) => ({
      idAfiliado: "",
      afiliado: null,
      aseguradora: null,
      branding: null,
      setIdAfiliado: (id) => set({ idAfiliado: id }),
      setAfiliado: (afiliado, aseguradora, branding) =>
        set({
          idAfiliado: afiliado.idAfiliado,
          afiliado,
          aseguradora,
          branding,
        }),
      clear: () =>
        set({
          idAfiliado: "",
          afiliado: null,
          aseguradora: null,
          branding: null,
        }),
    }),
    {
      name: "copagobot.afiliado",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        idAfiliado: state.idAfiliado,
        afiliado: state.afiliado,
        aseguradora: state.aseguradora,
        branding: state.branding,
      }),
    },
  ),
)
