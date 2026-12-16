import type { components } from "@/lib/api/schema";

type ProcessingStatus = components["schemas"]["ProcessingStatus"];
type StepStatus = components["schemas"]["StepStatus"];
type StepName = components["schemas"]["StepName"];
type Trigger = components["schemas"]["ProcessingTrigger"];
type RunStatus = components["schemas"]["RunStatus"];

/** Color de una etiqueta de estado. */
export type Tone = "success" | "warning" | "danger" | "neutral" | "info";

export const STEP_LABELS: Record<StepName, string> = {
  collection: "Recolección",
  matching: "Coincidencias",
  ai: "Modo IA",
  delivery: "Correo",
  cleanup: "Limpieza",
};

export const STEP_STATUS: Record<StepStatus, { label: string; tone: Tone }> = {
  pending: { label: "Pendiente", tone: "neutral" },
  running: { label: "En curso", tone: "info" },
  success: { label: "Correcto", tone: "success" },
  partial: { label: "Con errores", tone: "warning" },
  failed: { label: "Falló", tone: "danger" },
  skipped: { label: "Omitido", tone: "neutral" },
};

export const RUN_STATUS: Record<
  ProcessingStatus,
  { label: string; tone: Tone }
> = {
  running: { label: "En curso", tone: "info" },
  retrying: { label: "Reintentando el correo", tone: "warning" },
  completed: { label: "Completado", tone: "success" },
  completed_with_errors: { label: "Completado con errores", tone: "warning" },
  failed: { label: "Falló", tone: "danger" },
};

export const SCRAPING_STATUS: Record<RunStatus, { label: string; tone: Tone }> =
  {
    success: { label: "Correcto", tone: "success" },
    partial: { label: "Con errores", tone: "warning" },
    failed: { label: "Falló", tone: "danger" },
  };

export const TRIGGER_LABELS: Record<Trigger, string> = {
  scheduled: "Programado",
  manual: "Manual",
  recovery: "Recuperación",
};

type Counter = {
  key: string;
  one: string;
  many: string;
  /** Se oculta cuando vale 0 (contadores que solo importan si pasan). */
  hideZero?: boolean;
};

const c = (
  key: string,
  one: string,
  many: string,
  hideZero = false,
): Counter => ({
  key,
  one,
  many,
  hideZero,
});

/**
 * Contadores que la API guarda en el resumen de cada paso, en el orden en que se
 * muestran. La misma clave significa cosas distintas según el paso: "articles" son
 * los titulares de la edición en la recolección y los borrados en la limpieza.
 */
const STEP_COUNTERS: Record<StepName, Counter[]> = {
  collection: [
    c("new_articles", "titular nuevo", "titulares nuevos"),
    c("articles", "titular en la edición", "titulares en la edición"),
    c("feeds", "feed", "feeds"),
    c("feeds_failed", "feed con error", "feeds con error", true),
  ],
  matching: [
    c("matches", "coincidencia", "coincidencias"),
    c("keywords", "palabra clave", "palabras clave"),
    c("articles", "titular", "titulares"),
  ],
  ai: [
    c("matches", "coincidencia", "coincidencias"),
    c("users", "usuario", "usuarios"),
    c("keywords", "palabra clave", "palabras clave"),
    c("summaries_created", "resumen nuevo", "resúmenes nuevos", true),
    c(
      "summaries_reused",
      "resumen reutilizado",
      "resúmenes reutilizados",
      true,
    ),
    c(
      "summaries_missing",
      "resumen no disponible",
      "resúmenes no disponibles",
      true,
    ),
    c(
      "fallback_keywords",
      "palabra con respaldo semántico",
      "palabras con respaldo semántico",
      true,
    ),
    c("keyword_scores", "score", "scores", true),
  ],
  delivery: [
    c("sent", "correo enviado", "correos enviados"),
    c("would_send", "correo se enviaría", "correos se enviarían"),
    c("already_sent", "ya enviado", "ya enviados", true),
    c("failed", "fallido", "fallidos", true),
    c("skipped", "omitido", "omitidos", true),
  ],
  cleanup: [
    c("articles", "titular", "titulares"),
    c("matches", "coincidencia", "coincidencias"),
    c("keyword_scores", "score", "scores"),
    c("article_contents", "noticia descargada", "noticias descargadas"),
    c("summaries", "resumen", "resúmenes"),
  ],
};

/**
 * {"sent": 2, "failed": 0} → "2 correos enviados". Las claves que no estén en la
 * tabla se muestran con su nombre original, para notar si el backend agrega una.
 */
export function describeSummary(
  step: StepName,
  summary: Record<string, number> | undefined,
): string | null {
  const values = summary ?? {};
  const counters = STEP_COUNTERS[step] ?? [];
  const known = new Set(counters.map((counter) => counter.key));

  const parts = counters
    .filter((counter) => counter.key in values)
    .filter((counter) => !(counter.hideZero && values[counter.key] === 0))
    .map((counter) => {
      const value = values[counter.key];
      return `${value} ${value === 1 ? counter.one : counter.many}`;
    });

  for (const [key, value] of Object.entries(values)) {
    if (!known.has(key)) parts.push(`${value} ${key.replaceAll("_", " ")}`);
  }

  if (parts.length === 0) return null;
  const text = parts.join(" · ");
  return step === "cleanup" ? `Borrados: ${text}` : text;
}
