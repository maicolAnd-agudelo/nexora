"use server";

import { refresh, revalidatePath } from "next/cache";
import { z } from "zod";
import { failure, type ActionResult } from "@/lib/actions/result";
import {
  runAIMatching,
  runMatching,
  testKeyword,
  type KeywordTestResponse,
} from "@/lib/api/matching";

export type LabRunSummary = {
  semanticMatches: number;
  aiMatches: number | null;
  aiError: string | null;
};

/**
 * Calcula las coincidencias de la edición en curso: semánticas y, si hay usuarios
 * en modo IA, también las de la IA. No envía nada; a las 19:00 se recalculan.
 */
export async function runLabAction(includeAI: boolean): Promise<ActionResult<LabRunSummary>> {
  try {
    const semantic = await runMatching();
    const ai = includeAI ? await runAIMatching() : null;
    revalidatePath("/laboratorio");
    revalidatePath("/vista-previa");
    refresh();
    return {
      ok: true,
      data: { semanticMatches: semantic.matches, aiMatches: ai?.matches ?? null, aiError: ai?.error ?? null },
    };
  } catch (error) {
    return failure(error, { 409: "Ya hay un cálculo de coincidencias en curso. Espera a que termine." });
  }
}

const keywordSchema = z.string().trim().min(1, "Escribe el tema que quieres probar.").max(100);

export async function testKeywordAction(keyword: string): Promise<ActionResult<KeywordTestResponse>> {
  const parsed = keywordSchema.safeParse(keyword);
  if (!parsed.success) return { ok: false, error: parsed.error.issues[0].message };
  try {
    return { ok: true, data: await testKeyword(parsed.data, 20) };
  } catch (error) {
    return failure(error);
  }
}
