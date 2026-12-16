"use client";

import { useMemo, useState } from "react";
import { Search } from "lucide-react";
import type { components } from "@/lib/api/schema";
import { formatTime } from "@/lib/format";
import { cn } from "@/lib/utils";

type Article = components["schemas"]["ArticleResponse"];

const NO_SECTION = "Sin sección";

const normalize = (text: string) =>
  text.toLocaleLowerCase("es").normalize("NFD").replace(/\p{Diacritic}/gu, "");

/** Titulares de la edición agrupados por sección, con filtros por sección, medio y texto. */
export function EditionFront({ articles, timeZone }: { articles: Article[]; timeZone: string }) {
  const [section, setSection] = useState<string | null>(null);
  const [source, setSource] = useState("");
  const [query, setQuery] = useState("");

  const sections = useMemo(() => {
    const counts = new Map<string, number>();
    for (const article of articles) {
      const name = article.sections?.[0] ?? NO_SECTION;
      counts.set(name, (counts.get(name) ?? 0) + 1);
    }
    return [...counts].sort((a, b) => b[1] - a[1]);
  }, [articles]);

  const sources = useMemo(
    () => [...new Set(articles.map((article) => article.source_name))].sort((a, b) => a.localeCompare(b, "es")),
    [articles],
  );

  const groups = useMemo(() => {
    const q = normalize(query.trim());
    const visible = articles
      .filter((article) => !section || (article.sections?.[0] ?? NO_SECTION) === section)
      .filter((article) => !source || article.source_name === source)
      .filter((article) => !q || normalize(`${article.title} ${article.description ?? ""}`).includes(q))
      .sort((a, b) => b.published_at.localeCompare(a.published_at));

    const bySection = new Map<string, Article[]>();
    for (const article of visible) {
      const name = article.sections?.[0] ?? NO_SECTION;
      bySection.set(name, [...(bySection.get(name) ?? []), article]);
    }
    return [...bySection].sort((a, b) => b[1].length - a[1].length);
  }, [articles, section, source, query]);

  const shown = groups.reduce((total, [, items]) => total + items.length, 0);

  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-col gap-4 border-y border-ink py-4">
        <div role="group" aria-label="Filtrar por sección" className="flex flex-wrap gap-x-5 gap-y-1">
          <button
            type="button"
            aria-pressed={section === null}
            onClick={() => setSection(null)}
            className={cn("min-h-9 text-sm font-medium", section === null ? "text-brick underline underline-offset-4" : "hover:text-brick")}
          >
            Todas <span className="text-muted-foreground">{articles.length}</span>
          </button>
          {sections.map(([name, count]) => (
            <button
              key={name}
              type="button"
              aria-pressed={section === name}
              onClick={() => setSection(section === name ? null : name)}
              className={cn("min-h-9 text-sm font-medium", section === name ? "text-brick underline underline-offset-4" : "hover:text-brick")}
            >
              {name} <span className="text-muted-foreground">{count}</span>
            </button>
          ))}
        </div>
        <div className="flex flex-wrap gap-3">
          <div className="relative min-w-0 flex-1 sm:max-w-sm">
            <Search aria-hidden="true" className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
            <input
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Buscar en los titulares"
              aria-label="Buscar en los titulares"
              className="h-10 w-full border border-input bg-card pr-3 pl-9 text-sm outline-none focus:border-ink"
            />
          </div>
          {sources.length > 1 && (
            <select
              value={source}
              onChange={(event) => setSource(event.target.value)}
              aria-label="Filtrar por medio"
              className="h-10 border border-input bg-card px-3 text-sm"
            >
              <option value="">Todos los medios</option>
              {sources.map((name) => (
                <option key={name} value={name}>
                  {name}
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {shown === 0 ? (
        <p className="font-serif text-lg text-muted-foreground">
          {articles.length === 0
            ? "Todavía no hay titulares en esta edición. El worker recolecta durante el día, o puedes recolectar desde Procesamiento."
            : "Ningún titular coincide con los filtros."}
        </p>
      ) : (
        groups.map(([name, items]) => (
          <section key={name} aria-labelledby={`seccion-${name}`} className="flex flex-col gap-4">
            <h2
              id={`seccion-${name}`}
              className="border-b-2 border-ink pb-1.5 font-serif text-2xl font-semibold"
            >
              {name} <span className="text-base font-normal text-muted-foreground">· {items.length}</span>
            </h2>
            <ul className="grid gap-x-8 gap-y-5 md:grid-cols-2">
              {items.map((article) => (
                <li key={article.id ?? article.url} className="flex flex-col gap-1 border-b border-border pb-4">
                  <a
                    href={article.url}
                    target="_blank"
                    rel="noreferrer"
                    className="font-serif text-lg leading-snug font-semibold text-balance hover:text-brick"
                  >
                    {article.title}
                  </a>
                  {article.description && (
                    <p className="line-clamp-3 text-sm leading-relaxed text-muted-foreground">{article.description}</p>
                  )}
                  <p className="text-xs tracking-wide text-muted-foreground uppercase">
                    {article.source_name} · {formatTime(article.published_at, timeZone)}
                  </p>
                </li>
              ))}
            </ul>
          </section>
        ))
      )}
    </div>
  );
}
