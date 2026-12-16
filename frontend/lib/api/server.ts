import "server-only";

import createClient from "openapi-fetch";
import { io } from "next/cache";
import { redirect } from "next/navigation";
import { API_URL } from "@/lib/config";
import { EXPIRED_PATH } from "@/lib/auth/constants";
import { getSessionToken } from "@/lib/auth/session";
import type { paths } from "@/lib/api/schema";

/**
 * fetch propio del cliente: agrega el JWT de la cookie y reacciona si la API lo
 * rechaza.
 *
 * Se usa esto y no un middleware de openapi-fetch porque los middlewares generan
 * un id con Math.random(), y con Cache Components Next.js no permite valores
 * aleatorios mientras prerenderiza.
 *
 * io() avisa a Next.js que lo que sigue es una llamada de red de cada petición:
 * al prerenderizar se detiene aquí (se muestra el fallback del Suspense) y no
 * llega a fetch, que internamente usa Date.now().
 */
async function authFetch(request: Request): Promise<Response> {
  await io();
  const token = await getSessionToken();
  if (token) request.headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(request, { cache: "no-store" });

  // Token vencido o revocado (logout, cambio de contraseña, usuario pausado):
  // se borra la cookie y se vuelve al login. redirect() lanza una excepción que
  // Next.js atiende, así que no se debe envolver la llamada en un try/catch.
  if (response.status === 401) redirect(EXPIRED_PATH);
  return response;
}

/**
 * Cliente tipado de la API de Nexora para Server Components y Server Actions.
 *
 * Los tipos salen de lib/api/schema.d.ts (pnpm api:types), generados desde el
 * OpenAPI del backend: si cambia un endpoint, TypeScript avisa aquí.
 */
export const api = createClient<paths>({ baseUrl: API_URL, fetch: authFetch });

/** Error de la API con el mensaje que devuelve FastAPI en "detail". */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Convierte el cuerpo de error de FastAPI en un texto para mostrar. */
export function errorMessage(
  body: unknown,
  fallback = "La API respondió con un error.",
): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => (item as { msg?: unknown })?.msg)
      .filter((msg): msg is string => typeof msg === "string");
    if (messages.length > 0) return messages.join(" ");
  }
  return fallback;
}

/**
 * Devuelve los datos de una respuesta de openapi-fetch o lanza ApiError.
 *
 *   const users = unwrap(await api.GET("/users"));
 */
export function unwrap<T>(result: {
  data?: T;
  error?: unknown;
  response: Response;
}): T {
  if (result.error !== undefined || result.data === undefined) {
    throw new ApiError(result.response.status, errorMessage(result.error));
  }
  return result.data;
}
