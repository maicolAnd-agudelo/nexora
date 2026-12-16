"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { ExternalLink, FlaskConical, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { StatusBadge } from "@/components/status-badge";
import { FieldError } from "@/components/users/field-error";
import { FormMessage } from "@/components/users/form-message";
import { testAIAction } from "@/lib/actions/ai";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";
import { formatEdition, formatNumber } from "@/lib/format";
import { METHOD_LABELS } from "@/lib/source-labels";
import { aiTestSchema, type AITestInput, type AITestValues } from "@/lib/validation/ai";

type AITestResponse = components["schemas"]["AITestResponse"];

const seconds = (value: number | null) =>
  value === null ? null : `${value.toLocaleString("es-CO", { maximumFractionDigits: 1 })} s`;

/** Prueba una palabra con la IA sobre la edición en curso, sin guardar nada. */
export function AITestPanel({ configuredModel }: { configuredModel: string }) {
  const [result, setResult] = useState<ActionResult<AITestResponse> | null>(null);
  const [threshold, setThreshold] = useState<number | null>(null);
  const { register, handleSubmit, formState } = useForm<AITestInput, unknown, AITestValues>({
    resolver: zodResolver(aiTestSchema),
    defaultValues: {
      keyword: "",
      threshold: undefined as unknown as number,
      model: "",
      summarize: true,
    },
  });
  const { errors, isSubmitting } = formState;

  const onSubmit = handleSubmit(async (values) => {
    setResult(null);
    setThreshold(values.threshold);
    setResult(await testAIAction(values));
  });

  const data = result?.ok ? result.data : null;

  return (
    <div className="flex flex-col gap-5">
      <form onSubmit={onSubmit} noValidate className="flex flex-col gap-4">
        <div className="grid gap-4 sm:grid-cols-[minmax(0,1fr)_8rem_minmax(0,14rem)]">
          <div className="flex flex-col gap-2">
            <Label htmlFor="ai-keyword">Palabra clave</Label>
            <Input id="ai-keyword" placeholder="Ej.: fútbol" aria-invalid={errors.keyword ? true : undefined} {...register("keyword")} className="h-10" />
            <FieldError message={errors.keyword?.message} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="ai-threshold">Umbral</Label>
            <Input id="ai-threshold" type="number" inputMode="numeric" min={1} max={100} placeholder="1–100" aria-invalid={errors.threshold ? true : undefined} {...register("threshold", { valueAsNumber: true })} className="h-10" />
            <FieldError message={errors.threshold?.message} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="ai-model">Otro modelo (opcional)</Label>
            <Input id="ai-model" placeholder={configuredModel} {...register("model")} className="h-10 font-mono text-sm" />
          </div>
        </div>
        <label className="flex cursor-pointer items-center gap-2.5 text-sm">
          <input type="checkbox" {...register("summarize")} className="size-4 accent-primary" />
          Escribir también el resumen (tarda más)
        </label>
        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" className="h-10" disabled={isSubmitting}>
            {isSubmitting ? <Loader2 className="animate-spin" /> : <FlaskConical />}
            {isSubmitting ? "Consultando a la IA…" : "Probar"}
          </Button>
          {isSubmitting && (
            <span role="status" className="text-sm text-muted-foreground">
              Puede tardar un minuto o más según el modelo y la GPU.
            </span>
          )}
        </div>
      </form>

      {result && !result.ok && <FormMessage error={result.error} />}

      {data && (
        <div className="flex flex-col gap-4 rounded-lg border border-border p-4">
          <p className="text-sm text-muted-foreground">
            <strong className="font-semibold text-foreground">{data.keyword}</strong> con{" "}
            <span className="font-mono">{data.model}</span> sobre la edición del {formatEdition(data.edition, false)}:{" "}
            {data.candidates.length} candidatos de {formatNumber(data.total_articles)} titulares
            {data.scoring_seconds !== null && ` · puntaje en ${seconds(data.scoring_seconds)}`}
            {data.summary_seconds !== null && ` · resumen en ${seconds(data.summary_seconds)}`}.
          </p>
          {threshold !== null && (
            <p className="text-xs text-muted-foreground">En verde, los que pasan el umbral de {threshold}.</p>
          )}
          {data.unscored > 0 && (
            <FormMessage error={`La IA no calificó ${data.unscored} ${data.unscored === 1 ? "candidato" : "candidatos"} ni en el reintento.`} />
          )}

          {data.candidates.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[36rem] text-sm">
                <thead className="text-left text-xs uppercase tracking-wide text-muted-foreground">
                  <tr className="border-b border-border">
                    <th className="py-2 pr-3 font-semibold">Titular</th>
                    <th className="px-3 py-2 text-right font-semibold">Semántico</th>
                    <th className="px-3 py-2 text-right font-semibold">IA</th>
                    <th className="py-2 pl-3 font-semibold">Señales</th>
                  </tr>
                </thead>
                <tbody>
                  {[...data.candidates]
                    .sort((a, b) => (b.ai_score ?? -1) - (a.ai_score ?? -1))
                    .map((candidate) => {
                      const passes = candidate.ai_score !== null && threshold !== null && candidate.ai_score >= threshold;
                      return (
                        <tr key={candidate.article_id} className="border-b border-border last:border-b-0">
                          <td className="py-2.5 pr-3">
                            <a href={candidate.url} target="_blank" rel="noreferrer" className="inline-flex items-start gap-1 hover:underline">
                              {candidate.title}
                              <ExternalLink aria-hidden="true" className="mt-0.5 size-3 shrink-0 text-muted-foreground" />
                            </a>
                            <span className="block text-xs text-muted-foreground">{candidate.source_name}</span>
                          </td>
                          <td className="px-3 py-2.5 text-right tabular-nums text-muted-foreground">
                            {Math.round(candidate.semantic_score)}
                          </td>
                          <td className={`px-3 py-2.5 text-right font-semibold tabular-nums ${passes ? "text-success" : ""}`}>
                            {candidate.ai_score ?? "—"}
                          </td>
                          <td className="py-2.5 pl-3">
                            <span className="flex flex-wrap gap-1">
                              {candidate.literal_match && <StatusBadge label="Literal" tone="info" />}
                              {candidate.section_match && <StatusBadge label="Sección" tone="info" />}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                </tbody>
              </table>
            </div>
          )}

          {data.summary && (
            <div className="flex flex-col gap-2 border-t border-border pt-4">
              <p className="text-sm font-semibold">Resumen</p>
              <p className="text-sm leading-relaxed">{data.summary}</p>
              {data.summary_sources.length > 0 && (
                <ul className="flex flex-col gap-1 text-xs text-muted-foreground">
                  {data.summary_sources.map((source) => (
                    <li key={source.url}>
                      <a href={source.url} target="_blank" rel="noreferrer" className="hover:underline">
                        {source.title}
                      </a>{" "}
                      · {METHOD_LABELS[source.method]} · {formatNumber(source.chars)} caracteres
                      {source.partial && " · parcial"}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
