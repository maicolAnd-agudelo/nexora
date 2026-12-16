import "server-only";

import { api, longFetch, unwrap } from "@/lib/api/server";
import type { components } from "@/lib/api/schema";

export type Source = components["schemas"]["SourceResponse"];
export type Feed = components["schemas"]["Feed"];
export type SourceCreate = components["schemas"]["SourceCreate"];
export type SourceUpdate = components["schemas"]["SourceUpdate"];
export type FeedCreate = components["schemas"]["FeedCreate"];
export type FeedUpdate = components["schemas"]["FeedUpdate"];
export type SourcePreview = components["schemas"]["SourcePreview"];
export type ArticlePreview = components["schemas"]["ArticlePreview"];

const bySource = (id: string) => ({ params: { path: { source_id: id } } });
const byFeed = (sourceId: string, feedId: string) => ({
  params: { path: { source_id: sourceId, feed_id: feedId } },
});

export async function listSources(): Promise<Source[]> {
  return unwrap(await api.GET("/sources"));
}

export async function getSource(id: string): Promise<Source> {
  return unwrap(await api.GET("/sources/{source_id}", bySource(id)));
}

export async function createSource(body: SourceCreate): Promise<Source> {
  return unwrap(await api.POST("/sources", { body }));
}

/** Nombre y article_selector. El tipo no se cambia: se crea otra fuente. */
export async function updateSource(id: string, body: SourceUpdate): Promise<Source> {
  return unwrap(await api.PATCH("/sources/{source_id}", { ...bySource(id), body }));
}

export async function deleteSource(id: string): Promise<void> {
  const result = await api.DELETE("/sources/{source_id}", bySource(id));
  if (!result.response.ok) unwrap(result);
}

export async function enableSource(id: string): Promise<Source> {
  return unwrap(await api.POST("/sources/{source_id}/enable", bySource(id)));
}

export async function disableSource(id: string): Promise<Source> {
  return unwrap(await api.POST("/sources/{source_id}/disable", bySource(id)));
}

export async function addFeed(sourceId: string, body: FeedCreate): Promise<Source> {
  return unwrap(await api.POST("/sources/{source_id}/feeds", { ...bySource(sourceId), body }));
}

export async function updateFeed(sourceId: string, feedId: string, body: FeedUpdate): Promise<Source> {
  return unwrap(
    await api.PATCH("/sources/{source_id}/feeds/{feed_id}", { ...byFeed(sourceId, feedId), body }),
  );
}

export async function deleteFeed(sourceId: string, feedId: string): Promise<Source> {
  return unwrap(await api.DELETE("/sources/{source_id}/feeds/{feed_id}", byFeed(sourceId, feedId)));
}

export async function enableFeed(sourceId: string, feedId: string): Promise<Source> {
  return unwrap(
    await api.POST("/sources/{source_id}/feeds/{feed_id}/enable", byFeed(sourceId, feedId)),
  );
}

export async function disableFeed(sourceId: string, feedId: string): Promise<Source> {
  return unwrap(
    await api.POST("/sources/{source_id}/feeds/{feed_id}/disable", byFeed(sourceId, feedId)),
  );
}

/** Descarga los feeds del medio sin guardar nada: qué titulares se aceptarían. */
export async function previewFeeds(id: string): Promise<SourcePreview> {
  return unwrap(await api.POST("/sources/{source_id}/preview", { ...bySource(id), fetch: longFetch }));
}

/**
 * Prueba la extracción del texto de una noticia, sin guardar nada.
 *
 * - selector undefined: el article_selector guardado del medio.
 * - selector string: ese selector, sin cambiar el medio.
 * - selector null: sin selector (JSON-LD y trafilatura).
 */
export async function previewArticle(
  id: string,
  url: string,
  selector?: string | null,
): Promise<ArticlePreview> {
  const body = selector === undefined ? { url } : { url, selector };
  return unwrap(
    await api.POST("/sources/{source_id}/article-preview", { ...bySource(id), body, fetch: longFetch }),
  );
}
