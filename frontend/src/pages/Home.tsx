import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"

export function Home() {
  return (
    <main className="min-h-screen flex items-center justify-center bg-background p-6">
      <Card className="max-w-md w-full">
        <CardHeader>
          <CardTitle className="text-3xl">CopagoBot</CardTitle>
          <CardDescription>
            Estimador agentico de copago y cobertura medica para Ecuador.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-muted-foreground">
            Setup base listo. Chat, comparativa de hospitales y triage llegan en
            las proximas fases.
          </p>
          <Button disabled className="w-full">
            Empezar (proximamente)
          </Button>
        </CardContent>
      </Card>
    </main>
  )
}
