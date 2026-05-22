import {
  useState,
  type FormEvent,
  type KeyboardEvent,
} from "react"
import { Send } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

interface Props {
  onSend: (text: string) => void
  isLoading: boolean
  placeholder?: string
}

export function ChatInput({ onSend, isLoading, placeholder }: Props) {
  const [value, setValue] = useState("")

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault()
    const trimmed = value.trim()
    if (!trimmed || isLoading) return
    onSend(trimmed)
    setValue("")
  }

  const handleKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      handleSubmit(e)
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="flex gap-2 items-center"
      aria-label="Formulario de chat"
    >
      <Input
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onKeyDown={handleKey}
        placeholder={placeholder ?? "Cuéntame tu síntoma o procedimiento…"}
        disabled={isLoading}
        aria-label="Mensaje al asistente"
        autoFocus
        className="flex-1"
      />
      <Button
        type="submit"
        disabled={isLoading || !value.trim()}
        aria-label="Enviar mensaje"
        size="icon"
      >
        <Send className="h-4 w-4" />
      </Button>
    </form>
  )
}
