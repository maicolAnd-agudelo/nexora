import "server-only";

import { api, longFetch, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type MatchDetail = components["schemas"]["MatchDetail"];
export type MatchingRunResult = components["schemas"]["MatchingRunResult"];
export type AIRunResponse = components["schemas"]["AIRunResponse"];
export type KeywordTestResponse = components["schemas"]["KeywordTestResponse"];

/** Coincidencias guardadas de una edición (por defecto, la en curso), de un usuario. */
export async function listMatches(userId: string, edition?: string): Promise<MatchDetail[]> {
  return unwrap(
    await api.GET("/matching/matches", {
      params: { query: { user_id: userId, ...(edition ? { edition } : {}) } },
    }),
  );
}

/** Calcula y guarda las coincidencias semánticas de la edición en curso. */
export async function runMatching(): Promise<MatchingRunResult> {
  return unwrap(await api.POST("/matching/run", { fetch: longFetch }));
}

/** Calcula y guarda las del modo IA (usa Ollama: puede tardar varios minutos). */
export async function runAIMatching(): Promise<AIRunResponse> {
  return unwrap(await api.POST("/ai/run", { fetch: longFetch }));
}

/** Prueba un tema contra la edición en curso con el modelo semántico, sin guardar. */
export async function testKeyword(keyword: string, limit = 20): Promise<KeywordTestResponse> {
  return unwrap(await api.POST("/matching/test", { body: { keyword, limit }, fetch: longFetch }));
}
