import "server-only";

import { api, longFetch, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type ScrapingRun = components["schemas"]["ScrapingRunResponse"];
export type FeedRunResult = components["schemas"]["FeedRunResult"];

/** Recolecta ahora los titulares de la edición en curso. */
export async function collectNow(): Promise<ScrapingRun> {
  return unwrap(await api.POST("/scraping/collect", { fetch: longFetch }));
}
