import "server-only";

/**
 * Configuración del servidor de Next.js. Nada de esto llega al navegador: la URL de
 * la API solo la conoce el BFF, y el navegador habla únicamente con Next.js.
 */

/** URL interna de la API de Nexora, sin barra final. */
export const API_URL = (process.env.NEXORA_API_URL ?? "http://localhost:1930").replace(/\/+$/, "");

/**
 * Si la cookie de sesión lleva el atributo Secure (solo viaja por HTTPS).
 *
 * - "true" / "false": lo fija el administrador en el .env.
 * - Sin definir: se deduce de cada petición (x-forwarded-proto o el protocolo de la
 *   URL). Así funciona en http://localhost o en la red local y se protege sola
 *   detrás de un proxy con HTTPS.
 */
export const COOKIE_SECURE = process.env.NEXORA_COOKIE_SECURE;
