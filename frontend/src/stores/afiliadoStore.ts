import { create } from "zustand"
import { persist, createJSONStorage } from "zustand/middleware"

// TODO: ampliar con lastAfiliado en Fase 7
interface AfiliadoState {
  idAfiliado: string
  setIdAfiliado: (id: string) => void
  clear: () => void
}

export const useAfiliadoStore = create<AfiliadoState>()(
  persist(
    (set) => ({
      idAfiliado: "",
      setIdAfiliado: (id) => set({ idAfiliado: id }),
      clear: () => set({ idAfiliado: "" }),
    }),
    {
      name: "copagobot.afiliado",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({ idAfiliado: state.idAfiliado }),
    },
  ),
)
