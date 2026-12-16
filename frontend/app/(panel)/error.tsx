"use client";

import { AlertTriangle, RotateCw } from "lucide-react";

/** Se muestra si una pantalla del panel falla, casi siempre porque la API no responde. */
export default function PanelError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <section
      role="alert"
      className="flex flex-col items-start gap-4 rounded-xl border border-border bg-card p-6"
    >
      <div className="flex items-center gap-2.5 text-destructive">
        <AlertTriangle aria-hidden="true" className="size-5" />
        <h2 className="text-base font-semibold">No se pudo cargar esta pantalla</h2>
      </div>
      <p className="text-sm text-muted-foreground">
        Revisa que la API de Nexora esté encendida y que NEXORA_API_URL apunte a ella.
        {error.digest && <span className="block pt-1 text-xs">Referencia: {error.digest}</span>}
      </p>
      <button
        type="button"
        onClick={reset}
        className="inline-flex min-h-10 items-center gap-2 rounded-lg border border-input bg-card px-4 text-sm font-medium hover:bg-muted"
      >
        <RotateCw aria-hidden="true" className="size-4" />
        Reintentar
      </button>
    </section>
  );
}
