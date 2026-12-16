import "server-only";

import { api, unwrap } from "@/lib/api/server";

export type HomeStats = {
  articles: number;
  sources: number;
  activeFeeds: number;
  activeSubscribers: number;
  aiSubscribers: number;
};

/** Cifras de Inicio: titulares de la edición en curso, feeds y suscriptores. */
export async function getHomeStats(): Promise<HomeStats> {
  const [articles, sources, users] = await Promise.all([
    api.GET("/articles").then(unwrap),
    api.GET("/sources").then(unwrap),
    api.GET("/users").then(unwrap),
  ]);

  const enabledSources = sources.filter((source) => source.enabled !== false);
  const subscribers = users.filter((user) => user.enabled && user.subscription);

  return {
    articles: articles.length,
    sources: enabledSources.length,
    activeFeeds: enabledSources.reduce(
      (total, source) => total + (source.feeds ?? []).filter((feed) => feed.enabled !== false).length,
      0,
    ),
    activeSubscribers: subscribers.length,
    aiSubscribers: subscribers.filter((user) => user.subscription?.mode === "ai").length,
  };
}
