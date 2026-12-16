/** Nombre de la cookie httpOnly que guarda el JWT de la API. */
export const SESSION_COOKIE = "nexora_session";

/**
 * A dónde se va cuando la API rechaza el token (vencido o revocado). Es una página
 * y no un Route Handler: redirect() a un Route Handler falla en las navegaciones
 * del cliente y en las Server Actions ("unexpected response"). proxy.ts ve el
 * parámetro y borra la cookie en esa misma petición.
 */
export const EXPIRED_PATH = "/login?expirada=1";

/** Rutas que no necesitan sesión. */
export const PUBLIC_PATHS = ["/login"];

/**
 * Valida el destino al que se vuelve después del login: solo rutas internas,
 * para que nadie pueda usar ?next= para mandar al usuario a otro sitio.
 */
export function safeNext(value: unknown): string {
  if (
    typeof value !== "string" ||
    !value.startsWith("/") ||
    value.startsWith("//")
  ) {
    return "/";
  }
  if (value.startsWith("/login") || value.startsWith("/api/")) return "/";
  return value;
}
