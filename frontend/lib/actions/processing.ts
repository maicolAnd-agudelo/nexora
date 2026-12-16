"use server";

import { refresh, revalidatePath } from "next/cache";
import { unstable_rethrow } from "next/navigation";
import { z } from "zod";
import { ApiError } from "@/lib/api/server";
import { getSchedule, runProcessing, type ProcessingRun } from "@/lib/api/processing";
import { collectNow, type ScrapingRun } from "@/lib/api/scraping";

export type ActionResult<T> = { ok: true; data: T } | { ok: false; error: string };

const editionSchema = z.iso.date("Elige una fecha válida.");

function failure(error: unknown, busyMessage: string): { ok: false; error: string } {
  unstable_rethrow(error);
  if (error instanceof ApiError) {
    if (error.status === 409) return { ok: false, error: busyMessage };
    return { ok: false, error: error.message };
  }
  return { ok: false, error: "No se pudo conectar con la API de Nexora." };
}

/** Actualiza Procesamiento (historial) e Inicio (último procesamiento). */
function refreshScreens() {
  revalidatePath("/");
  refresh();
}

/**
 * Procesa una edición. El procesamiento real solo se permite con ediciones
 * cerradas: la edición en curso se procesa sola a las 19:00, y procesarla antes
 * la limpiaría y el worker la saltaría.
 */
export async function runProcessingAction(
  edition: string,
  dryRun: boolean,
): Promise<ActionResult<ProcessingRun>> {
  const parsed = editionSchema.safeParse(edition);
  if (!parsed.success) return { ok: false, error: parsed.error.issues[0].message };

  try {
    if (!dryRun) {
      const schedule = await getSchedule();
      if (parsed.data >= schedule.current_edition) {
        return {
          ok: false,
          error: "La edición en curso se procesa sola a las 19:00. Para probarla, usa un ensayo.",
        };
      }
    }
    const run = await runProcessing(parsed.data, dryRun);
    refreshScreens();
    return { ok: true, data: run };
  } catch (error) {
    return failure(error, "Ya hay un procesamiento en curso. Espera a que termine.");
  }
}

/** Recolecta ahora los titulares de la edición en curso. */
export async function collectAction(): Promise<ActionResult<ScrapingRun>> {
  try {
    const run = await collectNow();
    refreshScreens();
    return { ok: true, data: run };
  } catch (error) {
    return failure(error, "Ya hay una recolección en curso. Espera a que termine.");
  }
}
