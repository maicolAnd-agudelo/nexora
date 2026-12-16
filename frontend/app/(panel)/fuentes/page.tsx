import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/panel/page-header";
import { CardError, Skeleton } from "@/components/panel/section-card";
import { SourceList } from "@/components/sources/source-list";
import { listArticles } from "@/lib/api/articles";
import { load } from "@/lib/api/load";
import { listSources } from "@/lib/api/sources";
import { listUsers } from "@/lib/api/users";

export const metadata: Metadata = { title: "Fuentes" };

async function SourcesSection() {
  const [sources, articles, users] = await Promise.all([
    load(listSources),
    load(() => listArticles()),
    load(() => listUsers()),
  ]);
  if (!sources.ok) return <CardError message={sources.error} />;

  const articlesBySource: Record<string, number> = {};
  for (const article of articles.ok ? articles.data : []) {
    articlesBySource[article.source_id] = (articlesBySource[article.source_id] ?? 0) + 1;
  }
  const usesAI = users.ok && users.data.some((user) => user.enabled && user.subscription?.mode === "ai");

  return <SourceList sources={sources.data} articlesBySource={articlesBySource} usesAI={usesAI} />;
}

function SourcesSkeleton() {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {[0, 1].map((key) => (
        <div key={key} className="flex flex-col gap-3 rounded-xl border border-border bg-card p-5">
          <Skeleton className="h-9 w-40" />
          <Skeleton className="h-10 w-full" />
        </div>
      ))}
    </div>
  );
}

export default function SourcesPage() {
  return (
    <>
      <PageHeader
        title="Fuentes"
        description="Medios, feeds y selector para extraer la noticia completa."
        actions={
          <Button asChild className="h-10">
            <Link href="/fuentes/nueva">
              <Plus aria-hidden="true" />
              Nueva fuente
            </Link>
          </Button>
        }
      />
      <Suspense fallback={<SourcesSkeleton />}>
        <SourcesSection />
      </Suspense>
    </>
  );
}
