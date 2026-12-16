import Link from "next/link";
import { ChevronRight, Rss } from "lucide-react";
import { StatusBadge } from "@/components/status-badge";
import type { components } from "@/lib/api/schema";
import { formatNumber } from "@/lib/format";

type Source = components["schemas"]["SourceResponse"];

type SourceListProps = {
  sources: Source[];
  /** Titulares de la edición en curso por id de medio. */
  articlesBySource: Record<string, number>;
  /** Si hay suscriptores activos en modo IA: solo entonces importa el selector. */
  usesAI: boolean;
};

/** Tarjetas de los medios con sus feeds, titulares de hoy y selector. */
export function SourceList({ sources, articlesBySource, usesAI }: SourceListProps) {
  if (sources.length === 0) {
    return (
      <div className="flex flex-col items-start gap-2 rounded-xl border border-border bg-card p-6">
        <p className="text-sm font-semibold">Todavía no hay medios.</p>
        <p className="text-sm text-muted-foreground">
          Agrega uno con sus feeds RSS. Nexora no trae medios configurados: cada administrador es
          responsable de cumplir los términos de los medios que use.
        </p>
      </div>
    );
  }

  const sorted = [...sources].sort((a, b) => a.name.localeCompare(b.name, "es"));

  return (
    <ul className="grid gap-4 md:grid-cols-2">
      {sorted.map((source) => {
        const feeds = source.feeds ?? [];
        const active = feeds.filter((feed) => feed.enabled !== false).length;
        const enabled = source.enabled !== false;
        const today = source.id ? (articlesBySource[source.id] ?? 0) : 0;
        return (
          <li key={source.id}>
            <Link
              href={`/fuentes/${source.id}`}
              className="flex h-full flex-col gap-3 rounded-xl border border-border bg-card p-5 transition-colors hover:border-primary/40 hover:bg-muted/30"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex min-w-0 items-center gap-2.5">
                  <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                    <Rss aria-hidden="true" className="size-4" />
                  </span>
                  <span className="min-w-0">
                    <span className="block truncate font-semibold">{source.name}</span>
                    <span className="block text-xs text-muted-foreground uppercase">{source.type}</span>
                  </span>
                </div>
                <StatusBadge label={enabled ? "Activo" : "Pausado"} tone={enabled ? "success" : "neutral"} />
              </div>

              <dl className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <dt className="text-muted-foreground">Feeds activos</dt>
                  <dd className="font-semibold">
                    {active} de {feeds.length}
                  </dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Titulares de hoy</dt>
                  <dd className="font-semibold">{formatNumber(today)}</dd>
                </div>
              </dl>

              <div className="mt-auto flex items-center justify-between gap-3 border-t border-border pt-3 text-sm">
                {source.article_selector ? (
                  <span className="min-w-0 truncate font-mono text-xs text-muted-foreground">
                    {source.article_selector}
                  </span>
                ) : (
                  <span className={usesAI ? "text-warning" : "text-muted-foreground"}>
                    {usesAI ? "Sin selector: el modo IA usa la extracción automática" : "Sin selector"}
                  </span>
                )}
                <ChevronRight aria-hidden="true" className="size-4 shrink-0 text-muted-foreground" />
              </div>
            </Link>
          </li>
        );
      })}
    </ul>
  );
}
