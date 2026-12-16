"use server";

import { failure, type ActionResult } from "@/lib/actions/result";
import { changeOwnPassword } from "@/lib/api/account";
import { setSessionToken } from "@/lib/auth/session";
import { passwordSchema } from "@/lib/validation/users";

/**
 * Cambia la contraseña propia. La API cierra las demás sesiones y devuelve un
 * token nuevo: se guarda en la cookie para que esta sesión siga abierta.
 */
export async function changeOwnPasswordAction(
  currentPassword: string,
  newPassword: string,
): Promise<ActionResult> {
  if (!currentPassword) return { ok: false, error: "Escribe tu contraseña actual." };
  const parsed = passwordSchema.safeParse(newPassword);
  if (!parsed.success) return { ok: false, error: parsed.error.issues[0].message };
  if (currentPassword === newPassword) {
    return { ok: false, error: "La contraseña nueva debe ser distinta de la actual." };
  }
  try {
    const token = await changeOwnPassword(currentPassword, parsed.data);
    await setSessionToken(token.access_token, token.expires_in);
  } catch (error) {
    return failure(error);
  }
  return { ok: true, data: undefined };
}
