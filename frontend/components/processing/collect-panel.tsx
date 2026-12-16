"use client";

import { useState, useTransition } from "react";
import { Loader2, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { collectAction } from "@/lib/actions/processing";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";
import { formatNumber } from "@/lib/format";
import { SCRAPING_STATUS } from "@/lib/processing-labels";
import { StatusBadge } from "@/components/status-badge";
import { CardError } from "@/components/panel/section-card";

type ScrapingRun = components["schemas"]["ScrapingRunResponse"];

/** Recolección manual de la edición en curso y su resultado por feed. */
export function CollectPanel() {
  const [result, setResult] = useState<ActionResult<ScrapingRun> | null>(null);
  const [pending, startTransition] = useTransition();

  function collect() {
    setResult(null);
    startTransition(async () => setResult(await collectAction()));
  }

  const feeds = result?.ok ? (result.data.feeds ?? []) : [];
  const totalNew = feeds.reduce((sum, feed) => sum + (feed.new ?? 0), 0);
  const totalFound = feeds.reduce((sum, feed) => sum + (feed.found ?? 0), 0);
  const failed = feeds.filter((feed) => feed.status === "error");

  return (
    <div className="flex flex-col gap-4">
      <div>
        <Button type="button" variant="outline" className="h-10" disabled={pending} onClick={collect}>
          {pending ? <Loader2 className="animate-spin" /> : <RefreshCw />}
          {pending ? "Recolectando…" : "Recolectar ahora"}
        </Button>
      </div>

      {result && !result.ok && <CardError message={result.error} />}

      {result?.ok && (
        <div className="flex flex-col gap-3 rounded-lg border border-border p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm">
              <strong className="font-semibold">{formatNumber(totalNew)} titulares nuevos</strong>{" "}
              <span className="text-muted-foreground">
                de {formatNumber(totalFound)} encontrados en {feeds.length}{" "}
                {feeds.length === 1 ? "feed" : "feeds"}.
              </span>
            </p>
            <StatusBadge {...SCRAPING_STATUS[result.data.status]} />
          </div>
          {failed.length > 0 && (
            <ul className="flex flex-col gap-2">
              {failed.map((feed) => (
                <li key={feed.feed_id} className="rounded-md bg-muted px-3 py-2 text-xs">
                  <span className="font-semibold">{feed.source_name}</span>{" "}
                  <span className="break-all text-muted-foreground">{feed.feed_url}</span>
                  {feed.error && <span className="mt-1 block text-destructive">{feed.error}</span>}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
