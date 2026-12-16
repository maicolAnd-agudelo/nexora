"use client";

import { useState, useTransition } from "react";
import { Loader2, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/status-badge";
import { CardError } from "@/components/panel/section-card";
import { checkAIStatusAction } from "@/lib/actions/ai";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";

type AIStatus = components["schemas"]["AIStatus"];

export function statusBadge(status: AIStatus) {
  if (!status.configured) return { label: "Sin configurar", tone: "neutral" as const };
  if (!status.reachable) return { label: "Sin conexión", tone: "danger" as const };
  if (!status.model_available) return { label: "Falta el modelo", tone: "warning" as const };
  return { label: "En línea", tone: "success" as const };
}

/** Estado de Ollama con un botón para volver a comprobar. */
export function AIStatusPanel({ initial }: { initial: ActionResult<AIStatus> }) {
  const [result, setResult] = useState(initial);
  const [pending, startTransition] = useTransition();

  return (
    <div className="flex flex-col gap-4">
      {!result.ok ? (
        <CardError message={result.error} />
      ) : (
        <div className="flex flex-col gap-3">
          <div className="flex flex-wrap items-center gap-3">
            <StatusBadge {...statusBadge(result.data)} />
            <span className="text-sm">
              <strong className="font-semibold">{result.data.model}</strong>
              {result.data.base_url && <span className="text-muted-foreground"> en {result.data.base_url}</span>}
            </span>
          </div>
          {result.data.reachable && (
            <p className="text-sm text-muted-foreground">
              Modelos instalados: {result.data.available_models.join(", ") || "ninguno"}.
            </p>
          )}
          {!result.data.configured && (
            <p className="text-sm text-muted-foreground">
              Falta la URL de Ollama. Mientras tanto, los usuarios en modo IA reciben el resultado semántico.
            </p>
          )}
          {result.data.error && <CardError message={result.data.error} />}
        </div>
      )}
      <div>
        <Button
          variant="outline"
          className="h-10"
          disabled={pending}
          onClick={() => startTransition(async () => setResult(await checkAIStatusAction()))}
        >
          {pending ? <Loader2 className="animate-spin" /> : <RefreshCw />}
          {pending ? "Comprobando…" : "Volver a comprobar"}
        </Button>
      </div>
    </div>
  );
}
