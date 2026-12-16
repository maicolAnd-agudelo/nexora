import "server-only";

import { cache } from "react";
import { redirect } from "next/navigation";
import { ApiError, api, unwrap } from "@/lib/api/server";
import { EXPIRED_PATH } from "@/lib/auth/constants";
import { getSessionToken } from "@/lib/auth/session";

/**
 * El administrador de la sesión (GET /auth/me). Con cache() se consulta una sola vez
 * por petición aunque lo usen varios componentes.
 *
 * Si la API responde 404, el token es válido pero su usuario ya no existe (se
 * eliminó, o la cookie viene de otra instalación con la misma clave JWT, como el
 * backend local frente al de Docker): se trata igual que una sesión vencida.
 */
export const getCurrentUser = cache(async () => {
  if (!(await getSessionToken())) redirect("/login");
  try {
    return unwrap(await api.GET("/auth/me"));
  } catch (error) {
    if (error instanceof ApiError && error.status === 404)
      redirect(EXPIRED_PATH);
    throw error;
  }
});
