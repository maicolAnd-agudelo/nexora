import "server-only";

import { cache } from "react";
import { redirect } from "next/navigation";
import { api, unwrap } from "@/lib/api/server";
import { getSessionToken } from "@/lib/auth/session";

/**
 * El administrador de la sesión (GET /auth/me). Con cache() se consulta una sola vez
 * por petición aunque lo usen varios componentes.
 */
export const getCurrentUser = cache(async () => {
  if (!(await getSessionToken())) redirect("/login");
  return unwrap(await api.GET("/auth/me"));
});
