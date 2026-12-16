"use server";

import { refresh, revalidatePath } from "next/cache";
import { z } from "zod";
import { failure, type ActionResult } from "@/lib/actions/result";
import { getSchedule, runProcessing, type ProcessingRun } from "@/lib/api/processing";
import { collectNow, type ScrapingRun } from "@/lib/api/scraping";

const editionSchema = z.iso.date("Elige una fecha válida.");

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
    return failure(error, { 409: "Ya hay un procesamiento en curso. Espera a que termine." });
  }
}

/** Recolecta ahora los titulares de la edición en curso. */
export async function collectAction(): Promise<ActionResult<ScrapingRun>> {
  try {
    const run = await collectNow();
    refreshScreens();
    return { ok: true, data: run };
  } catch (error) {
    return failure(error, { 409: "Ya hay una recolección en curso. Espera a que termine." });
  }
}
