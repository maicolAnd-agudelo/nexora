import type { Metadata } from "next";
import { Suspense } from "react";
import { AIConfigForm } from "@/components/ai/ai-config-form";
import { AIStatusPanel } from "@/components/ai/ai-status-panel";
import { AITestPanel } from "@/components/ai/ai-test-panel";
import { PageHeader } from "@/components/panel/page-header";
import { CardError, SectionCard, Skeleton } from "@/components/panel/section-card";
import { getAIConfig, getAIStatus } from "@/lib/api/ai";
import { load } from "@/lib/api/load";

export const metadata: Metadata = { title: "IA" };

async function AISections() {
  const [config, status] = await Promise.all([load(getAIConfig), load(getAIStatus)]);
  if (!config.ok) return <CardError message={config.error} />;
  const values = config.data;
  const availableModels = status.ok ? status.data.available_models : [];

  return (
    <>
      <SectionCard title="Estado" description="Si Ollama responde y si el modelo configurado está instalado.">
        <AIStatusPanel initial={status} />
      </SectionCard>

      <SectionCard
        title="Configuración"
        description="Proveedor: Ollama en tu red. Se guarda en DATA/ai_config.json y se usa desde el próximo cálculo."
      >
        <AIConfigForm
          defaults={{
            base_url: values.base_url ?? "",
            model: values.model ?? "qwen2.5:latest",
            timeout_seconds: values.timeout_seconds ?? 180,
            context_tokens: values.context_tokens ?? 4096,
            candidates_per_keyword: values.candidates_per_keyword ?? 15,
            articles_per_summary: values.articles_per_summary ?? 6,
            max_chars_per_article: values.max_chars_per_article ?? 1500,
            section_match_floor: values.section_match_floor ?? 70,
          }}
          availableModels={availableModels}
        />
      </SectionCard>

      <SectionCard
        title="Probar una palabra"
        description="Preselección, puntaje con IA y resumen sobre la edición en curso. No guarda nada."
      >
        <AITestPanel configuredModel={values.model ?? "qwen2.5:latest"} />
      </SectionCard>
    </>
  );
}

function AISkeleton() {
  return (
    <>
      {[0, 1, 2].map((key) => (
        <div key={key} className="flex flex-col gap-3 rounded-xl border border-border bg-card p-6">
          <Skeleton className="h-5 w-40" />
          <Skeleton className="h-16 w-full" />
        </div>
      ))}
    </>
  );
}

export default function AIPage() {
  return (
    <>
      <PageHeader title="IA" description="Conexión con Ollama, modelo y parámetros del modo IA." />
      <Suspense fallback={<AISkeleton />}>
        <AISections />
      </Suspense>
    </>
  );
}
