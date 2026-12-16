"use client";

import { useState, useTransition } from "react";
import { Calculator, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { runLabAction, type LabRunSummary } from "@/lib/actions/lab";
import type { ActionResult } from "@/lib/actions/result";

/** Calcula las coincidencias de la edición en curso, con aviso de lo que tarda. */
export function LabRunButton({ includeAI }: { includeAI: boolean }) {
  const [result, setResult] = useState<ActionResult<LabRunSummary> | null>(null);
  const [pending, startTransition] = useTransition();

  return (
    <div className="flex flex-col gap-3 border-l-4 border-ink bg-card p-4">
      <p className="text-sm leading-relaxed">
        Las coincidencias se calculan en el procesamiento de las 19:00 y en los ensayos. Para ver cómo
        va el día, calcúlalas ahora: no se envía nada y a las 19:00 se recalculan igual.
        {includeAI && (
          <strong className="font-semibold">
            {" "}
            Hay usuarios en modo IA: el cálculo usa Ollama y puede tardar varios minutos.
          </strong>
        )}
      </p>
      <div className="flex flex-wrap items-center gap-3">
        <Button
          className="h-10"
          disabled={pending}
          onClick={() => {
            setResult(null);
            startTransition(async () => setResult(await runLabAction(includeAI)));
          }}
        >
          {pending ? <Loader2 className="animate-spin" /> : <Calculator />}
          {pending ? "Calculando…" : "Calcular con la edición actual"}
        </Button>
        {pending && <span role="status" className="text-sm text-muted-foreground">No cierres esta página.</span>}
      </div>
      {result && !result.ok && <p role="alert" className="text-sm text-brick">{result.error}</p>}
      {result?.ok && (
        <p role="status" className="text-sm">
          Listo: {result.data.semanticMatches}{" "}
          {result.data.semanticMatches === 1 ? "coincidencia semántica" : "coincidencias semánticas"}
          {result.data.aiMatches !== null && ` y ${result.data.aiMatches} del modo IA`}.
          {result.data.aiError && <span className="block text-brick">La IA falló y se usó el respaldo: {result.data.aiError}</span>}
        </p>
      )}
    </div>
  );
}
