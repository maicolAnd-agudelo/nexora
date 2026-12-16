"use server";

import { refresh, revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { failure, type ActionResult } from "@/lib/actions/result";
import {
  addFeed,
  createSource,
  deleteFeed,
  deleteSource,
  disableFeed,
  disableSource,
  enableFeed,
  enableSource,
  previewArticle,
  previewFeeds,
  updateFeed,
  updateSource,
  type ArticlePreview,
  type Source,
  type SourcePreview,
} from "@/lib/api/sources";
import {
  articleUrlSchema,
  feedSchema,
  sourceCreateSchema,
  sourceDetailsSchema,
  type FeedInput,
  type SourceCreateInput,
  type SourceDetailsInput,
} from "@/lib/validation/sources";

const ok = { ok: true, data: undefined } as const;

/** Actualiza la lista, el detalle e Inicio (cifras de feeds). */
function refreshSources(id?: string) {
  revalidatePath("/fuentes");
  if (id) revalidatePath(`/fuentes/${id}`);
  revalidatePath("/");
  refresh();
}

function invalid(message: string): { ok: false; error: string } {
  return { ok: false, error: message };
}

/** Crea una fuente RSS con sus feeds y lleva a su detalle. */
export async function createSourceAction(input: SourceCreateInput): Promise<ActionResult> {
  const parsed = sourceCreateSchema.safeParse(input);
  if (!parsed.success) return invalid(parsed.error.issues[0].message);

  let source: Source;
  try {
    source = await createSource({
      ...parsed.data,
      type: "rss",
      feeds: parsed.data.feeds.map((feed) => ({ ...feed, enabled: true })),
    });
  } catch (error) {
    return failure(error);
  }
  refreshSources();
  redirect(`/fuentes/${source.id}`);
}

export async function updateSourceAction(id: string, input: SourceDetailsInput): Promise<ActionResult> {
  const parsed = sourceDetailsSchema.safeParse(input);
  if (!parsed.success) return invalid(parsed.error.issues[0].message);
  try {
    await updateSource(id, parsed.data);
  } catch (error) {
    return failure(error);
  }
  refreshSources(id);
  return ok;
}

/** Guarda solo el selector (desde la prueba de extracción). */
export async function saveSelectorAction(id: string, selector: string | null): Promise<ActionResult> {
  try {
    await updateSource(id, { article_selector: selector?.trim() || null });
  } catch (error) {
    return failure(error);
  }
  refreshSources(id);
  return ok;
}

export async function toggleSourceAction(id: string, enable: boolean): Promise<ActionResult> {
  try {
    await (enable ? enableSource(id) : disableSource(id));
  } catch (error) {
    return failure(error);
  }
  refreshSources(id);
  return ok;
}

export async function deleteSourceAction(id: string): Promise<ActionResult> {
  try {
    await deleteSource(id);
  } catch (error) {
    return failure(error);
  }
  refreshSources();
  redirect("/fuentes");
}

export async function addFeedAction(sourceId: string, input: FeedInput): Promise<ActionResult> {
  const parsed = feedSchema.safeParse(input);
  if (!parsed.success) return invalid(parsed.error.issues[0].message);
  try {
    await addFeed(sourceId, { ...parsed.data, enabled: true });
  } catch (error) {
    return failure(error, { 409: "Ese feed ya está en este medio." });
  }
  refreshSources(sourceId);
  return ok;
}

export async function updateFeedAction(
  sourceId: string,
  feedId: string,
  input: FeedInput,
): Promise<ActionResult> {
  const parsed = feedSchema.safeParse(input);
  if (!parsed.success) return invalid(parsed.error.issues[0].message);
  try {
    await updateFeed(sourceId, feedId, parsed.data);
  } catch (error) {
    return failure(error, { 409: "Ese feed ya está en este medio." });
  }
  refreshSources(sourceId);
  return ok;
}

export async function toggleFeedAction(
  sourceId: string,
  feedId: string,
  enable: boolean,
): Promise<ActionResult> {
  try {
    await (enable ? enableFeed(sourceId, feedId) : disableFeed(sourceId, feedId));
  } catch (error) {
    return failure(error);
  }
  refreshSources(sourceId);
  return ok;
}

export async function deleteFeedAction(sourceId: string, feedId: string): Promise<ActionResult> {
  try {
    await deleteFeed(sourceId, feedId);
  } catch (error) {
    return failure(error);
  }
  refreshSources(sourceId);
  return ok;
}

export async function previewFeedsAction(sourceId: string): Promise<ActionResult<SourcePreview>> {
  try {
    return { ok: true, data: await previewFeeds(sourceId) };
  } catch (error) {
    return failure(error);
  }
}

/** mode: "saved" usa el guardado, "custom" el selector dado, "none" ninguno. */
export async function previewArticleAction(
  sourceId: string,
  url: string,
  mode: "saved" | "custom" | "none",
  selector?: string,
): Promise<ActionResult<ArticlePreview>> {
  const parsedUrl = articleUrlSchema.safeParse(url);
  if (!parsedUrl.success) return invalid(parsedUrl.error.issues[0].message);
  if (mode === "custom" && !selector?.trim()) return invalid("Escribe el selector que quieres probar.");

  try {
    const value = mode === "saved" ? undefined : mode === "none" ? null : selector!.trim();
    return { ok: true, data: await previewArticle(sourceId, parsedUrl.data, value) };
  } catch (error) {
    return failure(error);
  }
}
