import type { components } from "@/lib/api/schema";

type MatchDetail = components["schemas"]["MatchDetail"];
type Subscription = components["schemas"]["Subscription"];

/**
 * Coincidencias de un suscriptor por palabra clave: primero los temas y luego los
 * nombres exactos, como en el correo. Las palabras sin noticias se listan al final.
 */
export function UserMatches({ subscription, matches }: { subscription: Subscription; matches: MatchDetail[] }) {
  const words = [
    ...(subscription.keywords ?? []).map((keyword) => ({ keyword, type: "topic" as const })),
    ...(subscription.exact_keywords ?? []).map((keyword) => ({ keyword, type: "exact" as const })),
  ];
  const byWord = (keyword: string, type: "topic" | "exact") =>
    matches
      .filter((match) => match.keyword_type === type && match.keyword.toLocaleLowerCase("es") === keyword.toLocaleLowerCase("es"))
      .sort((a, b) => b.score - a.score);

  const withNews = words.filter((word) => byWord(word.keyword, word.type).length > 0);
  const without = words.filter((word) => byWord(word.keyword, word.type).length === 0);

  if (matches.length === 0) {
    return (
      <p className="font-serif text-lg text-muted-foreground">
        No hay coincidencias guardadas para hoy. Calcúlalas con el botón de arriba o espera el
        procesamiento de las 19:00.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-8">
      {withNews.map(({ keyword, type }) => {
        const items = byWord(keyword, type);
        return (
          <section key={`${type}-${keyword}`} className="flex flex-col gap-3">
            <h3 className="flex flex-wrap items-baseline gap-x-3 border-b-2 border-ink pb-1.5 font-serif text-2xl font-semibold">
              {keyword}
              <span className="text-sm font-normal text-muted-foreground">
                {type === "exact" ? "Nombre exacto" : "Tema"} · {items.length} {items.length === 1 ? "noticia" : "noticias"}
              </span>
            </h3>
            <ol className="flex flex-col">
              {items.map((match) => (
                <li key={match.id} className="grid grid-cols-[2.5rem_minmax(0,1fr)] gap-3 border-b border-border py-2.5">
                  <span className="text-right font-serif text-lg font-semibold tabular-nums text-brick">
                    {Math.round(match.score)}
                  </span>
                  <span className="min-w-0">
                    <a href={match.url} target="_blank" rel="noreferrer" className="font-serif leading-snug hover:text-brick">
                      {match.title}
                    </a>
                    <span className="block text-xs text-muted-foreground">
                      {match.source_name}
                      {match.sections.length > 0 && ` · ${match.sections.join(", ")}`}
                      {match.mode === "ai" && match.semantic_score !== null && ` · semántico ${Math.round(match.semantic_score)}`}
                      {type === "exact" ? " · mención exacta" : match.literal_match ? " · coincidencia literal" : ""}
                    </span>
                  </span>
                </li>
              ))}
            </ol>
          </section>
        );
      })}
      {without.length > 0 && (
        <p className="text-sm text-muted-foreground">
          Sin noticias hoy: {without.map((word) => word.keyword).join(", ")}.
        </p>
      )}
    </div>
  );
}
