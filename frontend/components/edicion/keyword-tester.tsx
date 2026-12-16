"use client";

import { useState, useTransition } from "react";
import { Loader2, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { testKeywordAction } from "@/lib/actions/lab";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";
import { formatNumber } from "@/lib/format";

type KeywordTestResponse = components["schemas"]["KeywordTestResponse"];

const pct = (value: number) => value.toLocaleString("es-CO", { maximumFractionDigits: 3 });

/** Prueba un tema con el modelo semántico para calibrar el umbral, sin guardar nada. */
export function KeywordTester({ threshold }: { threshold: number | null }) {
  const [keyword, setKeyword] = useState("");
  const [result, setResult] = useState<ActionResult<KeywordTestResponse> | null>(null);
  const [pending, startTransition] = useTransition();
  const data = result?.ok ? result.data : null;

  return (
    <div className="flex flex-col gap-4">
      <form
        noValidate
        onSubmit={(event) => {
          event.preventDefault();
          startTransition(async () => setResult(await testKeywordAction(keyword)));
        }}
        className="flex flex-wrap gap-3"
      >
        <input
          value={keyword}
          onChange={(event) => setKeyword(event.target.value)}
          placeholder="Ej.: inteligencia artificial"
          aria-label="Tema a probar"
          className="h-10 min-w-0 flex-1 border border-input bg-card px-3 text-sm outline-none focus:border-ink sm:max-w-sm"
        />
        <Button type="submit" className="h-10" disabled={pending}>
          {pending ? <Loader2 className="animate-spin" /> : <Search />}
          Probar el tema
        </Button>
      </form>

      {result && !result.ok && <p role="alert" className="text-sm text-brick">{result.error}</p>}

      {data && (
        <div className="flex flex-col gap-3">
          <p className="text-sm text-muted-foreground">
            Modelo <span className="font-mono">{data.model}</span> sobre {formatNumber(data.total_articles)} titulares.
            {data.stats &&
              ` Similitud en toda la edición: mínimo ${pct(data.stats.minimum)}, mediana ${pct(data.stats.median)}, p90 ${pct(data.stats.p90)}, máximo ${pct(data.stats.maximum)}.`}
            {threshold !== null && ` Con el umbral del suscriptor (${threshold}), llegarían los marcados con ●.`}
          </p>
          <ol className="flex flex-col">
            {data.results.map((item) => {
              const passes = threshold !== null && (item.score >= threshold || item.literal_match);
              return (
                <li key={item.article_id} className="grid grid-cols-[2.5rem_minmax(0,1fr)] gap-3 border-b border-border py-2.5">
                  <span className={`text-right font-serif text-lg font-semibold tabular-nums ${passes ? "text-brick" : "text-muted-foreground"}`}>
                    {Math.round(item.score)}
                  </span>
                  <span className="min-w-0">
                    <a href={item.url} target="_blank" rel="noreferrer" className="font-serif leading-snug hover:text-brick">
                      {passes && <span aria-label="Llegaría">● </span>}
                      {item.title}
                    </a>
                    <span className="block text-xs text-muted-foreground">
                      {item.source_name}
                      {item.sections.length > 0 && ` · ${item.sections.join(", ")}`} · similitud {pct(item.similarity)}
                      {item.literal_match && " · coincidencia literal"}
                    </span>
                  </span>
                </li>
              );
            })}
          </ol>
        </div>
      )}
    </div>
  );
}
