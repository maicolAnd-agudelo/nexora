import "server-only";

import { unstable_rethrow } from "next/navigation";
import { ApiError } from "@/lib/api/server";

export type Loaded<T> = { ok: true; data: T } | { ok: false; error: string };

/**
 * Ejecuta una llamada y devuelve el error como texto en vez de lanzarlo, para que
 * una tarjeta muestre su propio aviso sin tumbar toda la pantalla. Los redirect
 * (sesión vencida) se dejan pasar.
 */
export async function load<T>(call: () => Promise<T>): Promise<Loaded<T>> {
  try {
    return { ok: true, data: await call() };
  } catch (error) {
    unstable_rethrow(error);
    if (error instanceof ApiError) return { ok: false, error: error.message };
    return { ok: false, error: "No se pudo conectar con la API de Nexora." };
  }
}
