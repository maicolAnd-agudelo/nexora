import "server-only";

import { API_URL } from "@/lib/config";
import { ApiError, errorMessage } from "@/lib/api/server";
import { getSessionToken } from "@/lib/auth/session";
import type { components } from "@/lib/api/schema";

type TokenResponse = components["schemas"]["TokenResponse"];

/**
 * Cambia la contraseña propia (POST /auth/me/password) y devuelve el token nuevo.
 *
 * Usa fetch y no el cliente tipado: si la API respondiera 401 por la contraseña
 * actual, el cliente lo tomaría como sesión vencida y sacaría al usuario.
 */
export async function changeOwnPassword(
  currentPassword: string,
  newPassword: string,
): Promise<TokenResponse> {
  const token = await getSessionToken();
  const response = await fetch(`${API_URL}/auth/me/password`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token ?? ""}` },
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
    cache: "no-store",
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const fallback =
      response.status === 400 || response.status === 401 || response.status === 403
        ? "La contraseña actual no es correcta."
        : "No se pudo cambiar la contraseña.";
    throw new ApiError(response.status, errorMessage(body, fallback));
  }
  return body as TokenResponse;
}
