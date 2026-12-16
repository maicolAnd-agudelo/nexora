import { unstable_rethrow } from "next/navigation";
import { ApiError } from "@/lib/api/server";

/** Respuesta de una Server Action: los datos o un mensaje para mostrar. */
export type ActionResult<T = undefined> = { ok: true; data: T } | { ok: false; error: string };

/**
 * Convierte un error en un mensaje. Los redirect (sesión vencida) se dejan pasar.
 * Con statusMessages se reemplaza el mensaje de un código concreto (ej. 409).
 */
export function failure(
  error: unknown,
  statusMessages: Partial<Record<number, string>> = {},
): { ok: false; error: string } {
  unstable_rethrow(error);
  if (error instanceof ApiError) {
    return { ok: false, error: statusMessages[error.status] ?? error.message };
  }
  return { ok: false, error: "No se pudo conectar con la API de Nexora." };
}
