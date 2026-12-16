import Link from "next/link";
import { getAIStatus } from "@/lib/api/ai";
import { load } from "@/lib/api/load";
import { CardError, SectionCard, Skeleton } from "@/components/panel/section-card";
import { StatusBadge } from "@/components/status-badge";

const configLink = (
  <Link href="/ia" className="text-sm font-semibold text-primary hover:underline">
    Configurar la IA
  </Link>
);

/** Si Ollama responde y si el modelo configurado está instalado. */
export async function AIStatusCard() {
  const result = await load(getAIStatus);
  if (!result.ok) {
    return (
      <SectionCard title="Modo IA">
        <CardError message={result.error} />
      </SectionCard>
    );
  }
  const status = result.data;

  const badge = !status.configured
    ? { label: "Sin configurar", tone: "neutral" as const }
    : !status.reachable
      ? { label: "Sin conexión", tone: "danger" as const }
      : !status.model_available
        ? { label: "Falta el modelo", tone: "warning" as const }
        : { label: "En línea", tone: "success" as const };

  return (
    <SectionCard title="Modo IA" action={<StatusBadge {...badge} />}>
      <p className="text-sm leading-relaxed">
        {status.configured ? (
          <>
            {status.provider === "ollama" ? "Ollama" : status.provider} con{" "}
            <strong className="font-semibold">{status.model}</strong>
            {status.base_url && <span className="text-muted-foreground"> en {status.base_url}</span>}.
          </>
        ) : (
          "Falta la URL de Ollama. Sin ella, los usuarios en modo IA reciben el resultado semántico."
        )}
      </p>
      {status.reachable && !status.model_available && (
        <p className="text-sm text-muted-foreground">
          El modelo no está instalado en Ollama. Disponibles:{" "}
          {status.available_models.join(", ") || "ninguno"}.
        </p>
      )}
      {status.error && <CardError message={status.error} />}
      <div>{configLink}</div>
    </SectionCard>
  );
}

export function AIStatusCardSkeleton() {
  return (
    <SectionCard title="Modo IA" description="Consultando a Ollama…">
      <Skeleton className="h-5 w-full" />
    </SectionCard>
  );
}
