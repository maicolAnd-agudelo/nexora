"use server";

import { refresh, revalidatePath } from "next/cache";
import { failure, type ActionResult } from "@/lib/actions/result";
import {
  getAIStatus,
  testAI,
  updateAIConfig,
  type AIStatus,
  type AITestResponse,
} from "@/lib/api/ai";
import {
  aiConfigSchema,
  aiTestSchema,
  type AIConfigInput,
  type AITestInput,
} from "@/lib/validation/ai";

export async function saveAIConfigAction(input: AIConfigInput): Promise<ActionResult> {
  const parsed = aiConfigSchema.safeParse(input);
  if (!parsed.success) return { ok: false, error: parsed.error.issues[0].message };
  try {
    await updateAIConfig({ provider: "ollama", ...parsed.data });
  } catch (error) {
    return failure(error);
  }
  revalidatePath("/ia");
  revalidatePath("/");
  refresh();
  return { ok: true, data: undefined };
}

export async function checkAIStatusAction(): Promise<ActionResult<AIStatus>> {
  try {
    return { ok: true, data: await getAIStatus() };
  } catch (error) {
    return failure(error);
  }
}

export async function testAIAction(input: AITestInput): Promise<ActionResult<AITestResponse>> {
  const parsed = aiTestSchema.safeParse(input);
  if (!parsed.success) return { ok: false, error: parsed.error.issues[0].message };
  try {
    return { ok: true, data: await testAI(parsed.data) };
  } catch (error) {
    return failure(error);
  }
}
