/** Nombre de la cookie httpOnly que guarda el JWT de la API. */
export const SESSION_COOKIE = "nexora_session";

/** Ruta que borra la cookie y lleva al login cuando la API rechaza el token. */
export const EXPIRED_PATH = "/api/session/expired";

/** Rutas que no necesitan sesión. */
export const PUBLIC_PATHS = ["/login", EXPIRED_PATH];

/**
 * Valida el destino al que se vuelve después del login: solo rutas internas,
 * para que nadie pueda usar ?next= para mandar al usuario a otro sitio.
 */
export function safeNext(value: unknown): string {
  if (typeof value !== "string" || !value.startsWith("/") || value.startsWith("//")) {
    return "/";
  }
  if (value.startsWith("/login") || value.startsWith("/api/")) return "/";
  return value;
}
