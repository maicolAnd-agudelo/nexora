import "server-only";

import { cookies, headers } from "next/headers";
import { COOKIE_SECURE } from "@/lib/config";
import { SESSION_COOKIE } from "@/lib/auth/constants";

/** El JWT de la sesión actual, o null si no hay. */
export async function getSessionToken(): Promise<string | null> {
  return (await cookies()).get(SESSION_COOKIE)?.value ?? null;
}

async function isSecureRequest(): Promise<boolean> {
  if (COOKIE_SECURE === "true") return true;
  if (COOKIE_SECURE === "false") return false;
  const forwarded = (await headers()).get("x-forwarded-proto");
  return forwarded?.split(",")[0]?.trim() === "https";
}

/**
 * Guarda el token en una cookie httpOnly: el JavaScript del navegador no la puede
 * leer, y dura lo mismo que el JWT (expires_in de la API).
 *
 * Solo se puede llamar desde una Server Action o un Route Handler.
 */
export async function setSessionToken(token: string, expiresIn: number): Promise<void> {
  (await cookies()).set(SESSION_COOKIE, token, {
    httpOnly: true,
    secure: await isSecureRequest(),
    sameSite: "lax",
    path: "/",
    maxAge: expiresIn,
  });
}

/** Borra la cookie de sesión. Solo desde una Server Action o un Route Handler. */
export async function clearSessionToken(): Promise<void> {
  (await cookies()).delete(SESSION_COOKIE);
}
