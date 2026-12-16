import "server-only";

import { api, longFetch, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type ProcessingRun = components["schemas"]["ProcessingRun"];
export type ProcessingStep = components["schemas"]["ProcessingStep"];
export type ProcessingSchedule = components["schemas"]["ProcessingSchedule"];
export type ProcessingStatus = components["schemas"]["ProcessingStatus"];
export type StepStatus = components["schemas"]["StepStatus"];
export type StepName = components["schemas"]["StepName"];

/** Horario del worker y ediciones en curso y cerrada. */
export async function getSchedule(): Promise<ProcessingSchedule> {
  return unwrap(await api.GET("/processing/schedule"));
}

/** Últimas ejecuciones, más nuevas primero. */
export async function listRuns(limit = 20): Promise<ProcessingRun[]> {
  return unwrap(await api.GET("/processing/runs", { params: { query: { limit } } }));
}

/** La ejecución más reciente, o null si nunca se ha procesado nada. */
export async function getLastRun(): Promise<ProcessingRun | null> {
  const [run] = await listRuns(1);
  return run ?? null;
}

/**
 * Procesa una edición a mano. Con dryRun es un ensayo: no envía correos ni limpia.
 * Puede tardar varios minutos con el modo IA, por eso usa longFetch.
 */
export async function runProcessing(edition: string, dryRun: boolean): Promise<ProcessingRun> {
  return unwrap(
    await api.POST("/processing/run", {
      params: { query: { edition, dry_run: dryRun } },
      fetch: longFetch,
    }),
  );
}
