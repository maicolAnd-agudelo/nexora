"use client";

import { useState, useTransition } from "react";
import { ChevronDown, Loader2, Radio } from "lucide-react";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/status-badge";
import { CardError } from "@/components/panel/section-card";
import { previewFeedsAction } from "@/lib/actions/sources";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";
import { formatDateTime } from "@/lib/format";
import { DISCARD_LABELS } from "@/lib/source-labels";

type SourcePreview = components["schemas"]["SourcePreview"];
type FeedPreview = components["schemas"]["FeedPreview"];

function discardSummary(feed: FeedPreview): string | null {
  const counts = new Map<string, number>();
  for (const item of feed.items ?? []) {
    if (!item.accepted && item.discard_reason) {
      const label = DISCARD_LABELS[item.discard_reason];
      counts.set(label, (counts.get(label) ?? 0) + 1);
    }
  }
  if (counts.size === 0) return null;
  return [...counts].map(([label, count]) => `${count} ${label}`).join(" · ");
}

/** Descarga los feeds sin guardar nada y muestra qué titulares se aceptarían. */
export function FeedPreviewPanel({ sourceId }: { sourceId: string }) {
  const [result, setResult] = useState<ActionResult<SourcePreview> | null>(null);
  const [pending, startTransition] = useTransition();

  return (
    <div className="flex flex-col gap-4">
      <div>
        <Button
          variant="outline"
          className="h-10"
          disabled={pending}
          onClick={() => startTransition(async () => setResult(await previewFeedsAction(sourceId)))}
        >
          {pending ? <Loader2 className="animate-spin" /> : <Radio />}
          {pending ? "Descargando los feeds…" : "Probar los feeds"}
        </Button>
      </div>

      {result && !result.ok && <CardError message={result.error} />}

      {result?.ok && (
        <div className="flex flex-col gap-3">
          <p className="text-sm text-muted-foreground">
            Solo entran los titulares publicados entre el {formatDateTime(result.data.window_start)} y
            el {formatDateTime(result.data.window_end)}, la ventana de la edición en curso.
          </p>
          <ul className="flex flex-col rounded-lg border border-border">
            {result.data.feeds.map((feed) => {
              const items = feed.items ?? [];
              const accepted = items.filter((item) => item.accepted).length;
              const discarded = discardSummary(feed);
              return (
                <li key={feed.feed_id} className="border-b border-border last:border-b-0">
                  <details className="group">
                    <summary className="flex cursor-pointer list-none flex-wrap items-center gap-3 px-4 py-3 [&::-webkit-details-marker]:hidden">
                      <ChevronDown aria-hidden="true" className="size-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180" />
                      <span className="min-w-0 flex-1">
                        <span className="block text-sm font-medium">{feed.section ?? "Sin sección"}</span>
                        <span className="block break-all text-xs text-muted-foreground">{feed.feed_url}</span>
                      </span>
                      <span className="text-sm">
                        <strong className="font-semibold">{accepted}</strong>
                        <span className="text-muted-foreground"> de {items.length} aceptados</span>
                      </span>
                      <StatusBadge
                        label={feed.status === "ok" ? "Responde" : "Error"}
                        tone={feed.status === "ok" ? "success" : "danger"}
                      />
                    </summary>
                    <div className="flex flex-col gap-2 px-4 pb-4 pl-11">
                      {feed.error && <CardError message={feed.error} />}
                      {discarded && <p className="text-xs text-muted-foreground">Descartados: {discarded}.</p>}
                      {items.length > 0 && (
                        <ul className="flex flex-col gap-1.5">
                          {items.slice(0, 15).map((item, index) => (
                            <li key={`${item.url}-${index}`} className="flex gap-2 text-sm">
                              <span aria-hidden="true" className={item.accepted ? "text-success" : "text-muted-foreground"}>
                                {item.accepted ? "✓" : "–"}
                              </span>
                              <span className={item.accepted ? "" : "text-muted-foreground"}>
                                {item.title ?? "(sin título)"}
                                {!item.accepted && item.discard_reason && (
                                  <span className="text-xs"> · {DISCARD_LABELS[item.discard_reason]}</span>
                                )}
                              </span>
                            </li>
                          ))}
                          {items.length > 15 && (
                            <li className="text-xs text-muted-foreground">Y {items.length - 15} más.</li>
                          )}
                        </ul>
                      )}
                    </div>
                  </details>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}
