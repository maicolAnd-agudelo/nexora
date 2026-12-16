import "server-only";

import { api, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type AIStatus = components["schemas"]["AIStatus"];

/** Si Ollama responde y si el modelo configurado está instalado. */
export async function getAIStatus(): Promise<AIStatus> {
  return unwrap(await api.GET("/ai/status"));
}
