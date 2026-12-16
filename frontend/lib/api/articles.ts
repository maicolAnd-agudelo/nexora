import "server-only";

import { api, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type Article = components["schemas"]["ArticleResponse"];

/** Titulares de una edición (por defecto, la edición en curso). */
export async function listArticles(edition?: string): Promise<Article[]> {
  return unwrap(await api.GET("/articles", { params: { query: edition ? { edition } : {} } }));
}
