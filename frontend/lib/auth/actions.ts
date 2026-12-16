"use server";

import { redirect } from "next/navigation";
import { z } from "zod";
import { API_URL } from "@/lib/config";
import { errorMessage } from "@/lib/api/server";
import { safeNext } from "@/lib/auth/constants";
import { clearSessionToken, getSessionToken, setSessionToken } from "@/lib/auth/session";
import type { components } from "@/lib/api/schema";

type TokenResponse = components["schemas"]["TokenResponse"];

export type LoginState = {
  error?: string;
  fieldErrors?: { email?: string; password?: string };
  email?: string;
};

const loginSchema = z.object({
  email: z.email("Escribe un correo válido.").trim().toLowerCase(),
  password: z.string().min(1, "Escribe tu contraseña.").max(128),
});

function minutesFrom(retryAfter: string | null): number | null {
  const seconds = Number(retryAfter);
  return Number.isFinite(seconds) && seconds > 0 ? Math.ceil(seconds / 60) : null;
}

/**
 * Inicia sesión contra POST /auth/login (formulario OAuth2) y guarda el JWT en la
 * cookie httpOnly. Se llama a la API con fetch y no con el cliente tipado porque
 * aquí un 401 significa "datos incorrectos", no "sesión vencida".
 */
export async function login(_prev: LoginState, formData: FormData): Promise<LoginState> {
  const parsed = loginSchema.safeParse({
    email: formData.get("email"),
    password: formData.get("password"),
  });
  const email = String(formData.get("email") ?? "");

  if (!parsed.success) {
    const errors = z.flattenError(parsed.error).fieldErrors;
    return {
      email,
      fieldErrors: { email: errors.email?.[0], password: errors.password?.[0] },
    };
  }

  let response: Response;
  try {
    response = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        grant_type: "password",
        username: parsed.data.email,
        password: parsed.data.password,
      }),
      cache: "no-store",
    });
  } catch {
    return { email, error: "No se pudo conectar con la API de Nexora. Revisa que esté encendida." };
  }

  if (response.status === 429) {
    const minutes = minutesFrom(response.headers.get("Retry-After"));
    return {
      email,
      error: minutes
        ? `Demasiados intentos fallidos. Intenta de nuevo en ${minutes} ${minutes === 1 ? "minuto" : "minutos"}.`
        : "Demasiados intentos fallidos. Intenta de nuevo más tarde.",
    };
  }

  if (response.status === 401 || response.status === 400) {
    return { email, error: "Correo o contraseña incorrectos." };
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    return { email, error: errorMessage(body, "No se pudo iniciar sesión.") };
  }

  const token = (await response.json()) as TokenResponse;
  await setSessionToken(token.access_token, token.expires_in);
  redirect(safeNext(formData.get("next")));
}

/**
 * Cierra la sesión: la API invalida todos los tokens del administrador
 * (POST /auth/logout) y se borra la cookie. Si la API no responde, la cookie se
 * borra igual.
 */
export async function logout(): Promise<void> {
  const token = await getSessionToken();
  if (token) {
    await fetch(`${API_URL}/auth/logout`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      cache: "no-store",
    }).catch(() => undefined);
  }
  await clearSessionToken();
  redirect("/login");
}
