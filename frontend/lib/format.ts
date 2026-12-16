/**
 * Formatos de fecha y duración en español. Son funciones puras: sirven en el
 * servidor y en el navegador. Ninguna lee la hora actual (Date.now), así que no
 * afectan el prerenderizado.
 */

export const DEFAULT_TIMEZONE = "America/Bogota";

/** "15 dic, 7:00 p. m." */
export function formatDateTime(iso: string, timeZone = DEFAULT_TIMEZONE): string {
  return new Intl.DateTimeFormat("es-CO", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZone,
  }).format(new Date(iso));
}

/** "7:00 p. m." */
export function formatTime(iso: string, timeZone = DEFAULT_TIMEZONE): string {
  return new Intl.DateTimeFormat("es-CO", { hour: "numeric", minute: "2-digit", timeZone }).format(
    new Date(iso),
  );
}

/** "martes 15 de diciembre" a partir de "2026-12-15" (una edición es una fecha sin hora). */
export function formatEdition(edition: string, withWeekday = true): string {
  const [year, month, day] = edition.split("-").map(Number);
  return new Intl.DateTimeFormat("es-CO", {
    weekday: withWeekday ? "long" : undefined,
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(year, month - 1, day)));
}

/** "4 min 12 s", "38 s" o null si falta alguna de las dos fechas. */
export function formatDuration(start?: string | null, end?: string | null): string | null {
  if (!start || !end) return null;
  const seconds = Math.max(0, Math.round((new Date(end).getTime() - new Date(start).getTime()) / 1000));
  if (seconds < 60) return `${seconds} s`;
  const minutes = Math.floor(seconds / 60);
  const rest = seconds % 60;
  if (minutes < 60) return rest ? `${minutes} min ${rest} s` : `${minutes} min`;
  const hours = Math.floor(minutes / 60);
  return `${hours} h ${minutes % 60} min`;
}

/** 1234 → "1.234" */
export function formatNumber(value: number): string {
  return new Intl.NumberFormat("es-CO").format(value);
}
