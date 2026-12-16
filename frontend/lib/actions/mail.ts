"use server";

import { z } from "zod";
import { failure, type ActionResult } from "@/lib/actions/result";
import { listDeliveries, sendTestEmail, type Delivery, type EmailTestResult } from "@/lib/api/deliveries";

const testSchema = z.object({
  to: z.email("Escribe un correo válido.").trim(),
  userId: z.string().min(1).nullable(),
});

export async function sendTestEmailAction(
  to: string,
  userId: string | null,
): Promise<ActionResult<EmailTestResult>> {
  const parsed = testSchema.safeParse({ to, userId });
  if (!parsed.success) return { ok: false, error: parsed.error.issues[0].message };
  try {
    return { ok: true, data: await sendTestEmail({ to: parsed.data.to, user_id: parsed.data.userId }) };
  } catch (error) {
    return failure(error);
  }
}

export async function listDeliveriesAction(edition: string): Promise<ActionResult<Delivery[]>> {
  const parsed = z.iso.date("Elige una fecha válida.").safeParse(edition);
  if (!parsed.success) return { ok: false, error: parsed.error.issues[0].message };
  try {
    return { ok: true, data: await listDeliveries(parsed.data) };
  } catch (error) {
    return failure(error);
  }
}
