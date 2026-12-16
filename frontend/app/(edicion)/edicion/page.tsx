import type { Metadata } from "next";
import { Suspense } from "react";
import { EditionFront } from "@/components/edicion/edition-front";
import { SectionHeading } from "@/components/edicion/section-heading";
import { Skeleton } from "@/components/panel/section-card";
import { listArticles } from "@/lib/api/articles";
import { load } from "@/lib/api/load";
import { getSchedule } from "@/lib/api/processing";
import { DEFAULT_TIMEZONE, formatEdition, formatNumber } from "@/lib/format";

export const metadata: Metadata = { title: "Edición del día" };

async function Edition() {
  const [articles, schedule] = await Promise.all([load(() => listArticles()), load(getSchedule)]);
  const timeZone = schedule.ok ? schedule.data.timezone : DEFAULT_TIMEZONE;
  const list = articles.ok ? articles.data : [];

  return (
    <>
      <SectionHeading
        kicker={schedule.ok ? `Edición del ${formatEdition(schedule.data.current_edition)}` : "Edición en curso"}
        title="Edición del día"
        lead={`${formatNumber(list.length)} titulares recolectados desde las 19:00 de ayer, ordenados por sección. Cada uno lleva a la noticia original.`}
      />
      {articles.ok ? (
        <EditionFront articles={list} timeZone={timeZone} />
      ) : (
        <p className="border-l-4 border-brick pl-4 text-sm text-brick">{articles.error}</p>
      )}
    </>
  );
}

function EditionSkeleton() {
  return (
    <div className="flex flex-col gap-4">
      <Skeleton className="h-12 w-2/3" />
      <Skeleton className="h-6 w-full" />
      <Skeleton className="h-64 w-full" />
    </div>
  );
}

export default function EditionPage() {
  return (
    <Suspense fallback={<EditionSkeleton />}>
      <Edition />
    </Suspense>
  );
}
