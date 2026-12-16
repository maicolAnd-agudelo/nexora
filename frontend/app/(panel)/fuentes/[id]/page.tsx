import type { Metadata } from "next";
import { Suspense } from "react";
import { notFound } from "next/navigation";
import { BackLink } from "@/components/panel/back-link";
import { PageHeader } from "@/components/panel/page-header";
import { SectionCard, Skeleton } from "@/components/panel/section-card";
import { StatusBadge } from "@/components/status-badge";
import { ArticlePreviewPanel } from "@/components/sources/article-preview-panel";
import { FeedPreviewPanel } from "@/components/sources/feed-preview-panel";
import { FeedsManager } from "@/components/sources/feeds-manager";
import { SourceActions } from "@/components/sources/source-actions";
import { SourceDetailsForm } from "@/components/sources/source-details-form";
import { listArticles } from "@/lib/api/articles";
import { load } from "@/lib/api/load";
import { ApiError } from "@/lib/api/server";
import { getSource, type Source } from "@/lib/api/sources";

export const metadata: Metadata = { title: "Fuente" };

async function findSource(id: string): Promise<Source> {
  try {
    return await getSource(id);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
}

/** El id llega en params: con Cache Components se lee dentro del Suspense. */
async function SourceDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const [source, articles] = await Promise.all([findSource(id), load(() => listArticles())]);
  const sourceId = source.id ?? id;
  const enabled = source.enabled !== false;
  const headlines = (articles.ok ? articles.data : [])
    .filter((article) => article.source_id === sourceId)
    .sort((a, b) => b.published_at.localeCompare(a.published_at))
    .slice(0, 30)
    .map((article) => ({ title: article.title, url: article.url }));

  return (
    <>
      <PageHeader
        title={source.name}
        description={`Fuente ${source.type.toUpperCase()} · ${(source.feeds ?? []).length} feeds`}
        actions={<StatusBadge label={enabled ? "Activo" : "Pausado"} tone={enabled ? "success" : "neutral"} />}
      />

      <SectionCard title="Datos">
        <SourceDetailsForm
          sourceId={sourceId}
          defaults={{ name: source.name, article_selector: source.article_selector ?? "" }}
        />
      </SectionCard>

      <SectionCard title="Feeds">
        {source.type === "html" ? (
          <p className="text-sm text-muted-foreground">
            Las fuentes HTML todavía no se recolectan. Sus selectores de listado se editan desde la API.
          </p>
        ) : (
          <FeedsManager sourceId={sourceId} feeds={source.feeds ?? []} />
        )}
      </SectionCard>

      <SectionCard
        title="Probar los feeds"
        description="Descarga los feeds ahora, sin guardar nada, para ver qué titulares entrarían en la edición."
      >
        <FeedPreviewPanel sourceId={sourceId} />
      </SectionCard>

      <SectionCard
        title="Probar la extracción"
        description="Qué texto leería el modo IA de una noticia de este medio. No guarda nada hasta que elijas guardar el selector."
      >
        <ArticlePreviewPanel
          sourceId={sourceId}
          savedSelector={source.article_selector ?? null}
          headlines={headlines}
        />
      </SectionCard>

      <SectionCard title="Acciones">
        <SourceActions source={{ id: sourceId, name: source.name, enabled }} />
      </SectionCard>
    </>
  );
}

function SourceDetailSkeleton() {
  return (
    <>
      <Skeleton className="h-8 w-64" />
      {[0, 1, 2].map((key) => (
        <div key={key} className="flex flex-col gap-3 rounded-xl border border-border bg-card p-6">
          <Skeleton className="h-5 w-32" />
          <Skeleton className="h-10 w-full" />
        </div>
      ))}
    </>
  );
}

export default function SourcePage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <>
      <BackLink href="/fuentes" label="Fuentes" />
      <Suspense fallback={<SourceDetailSkeleton />}>
        <SourceDetail params={params} />
      </Suspense>
    </>
  );
}
