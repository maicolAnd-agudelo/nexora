import "server-only";

import { api, longFetch, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type Delivery = components["schemas"]["Delivery"];
export type EmailTestRequest = components["schemas"]["EmailTestRequest"];
export type EmailTestResult = components["schemas"]["EmailTestResult"];

/** Registro de envíos de una edición: uno por usuario. */
export async function listDeliveries(edition?: string): Promise<Delivery[]> {
  return unwrap(await api.GET("/deliveries", { params: { query: edition ? { edition } : {} } }));
}

/**
 * Correo de prueba. Sin user_id: un mensaje corto para verificar el SMTP. Con
 * user_id: el correo real de ese usuario, enviado a la dirección dada. No queda
 * en el registro de envíos.
 */
export async function sendTestEmail(body: EmailTestRequest): Promise<EmailTestResult> {
  return unwrap(await api.POST("/deliveries/test", { body, fetch: longFetch }));
}

/** El correo de un usuario tal como se enviaría hoy, en HTML o en texto plano. */
export async function previewEmail(userId: string, asText: boolean): Promise<string> {
  const result = await api.GET("/deliveries/preview", {
    params: { query: { user_id: userId, text: asText } },
    parseAs: "text",
  });
  return unwrap(result) as string;
}
