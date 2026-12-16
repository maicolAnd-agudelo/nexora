import "server-only";

import { api, longFetch, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type AIStatus = components["schemas"]["AIStatus"];
export type AIConfig = components["schemas"]["AIConfig"];
export type AIConfigUpdate = components["schemas"]["AIConfigUpdate"];
export type AITestRequest = components["schemas"]["AITestRequest"];
export type AITestResponse = components["schemas"]["AITestResponse"];

/** Si Ollama responde y si el modelo configurado está instalado. */
export async function getAIStatus(): Promise<AIStatus> {
  return unwrap(await api.GET("/ai/status"));
}

export async function getAIConfig(): Promise<AIConfig> {
  return unwrap(await api.GET("/ai/config"));
}

/** Reemplaza la configuración completa (DATA/ai_config.json). */
export async function updateAIConfig(body: AIConfigUpdate): Promise<AIConfig> {
  return unwrap(await api.PUT("/ai/config", { body }));
}

/** Preselección, score con IA y resumen de una palabra, sin guardar nada. Tarda. */
export async function testAI(body: AITestRequest): Promise<AITestResponse> {
  return unwrap(await api.POST("/ai/test", { body, fetch: longFetch }));
}
