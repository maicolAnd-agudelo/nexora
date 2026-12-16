import type { Metadata } from "next";
import { Suspense } from "react";
import { BackLink } from "@/components/panel/back-link";
import { PageHeader } from "@/components/panel/page-header";
import { Skeleton } from "@/components/panel/section-card";
import { SourceCreateForm } from "@/components/sources/source-create-form";

export const metadata: Metadata = { title: "Nueva fuente" };

export default function NewSourcePage() {
  return (
    <>
      <div className="flex flex-col gap-2">
        <BackLink href="/fuentes" label="Fuentes" />
        <PageHeader
          title="Nueva fuente"
          description="Un medio con sus feeds RSS. Revisa que sus términos permitan este uso."
        />
      </div>
      {/* La lista de feeds (useFieldArray) genera ids con crypto.randomUUID(): con Cache
          Components va en Suspense y se muestra un esqueleto mientras carga. */}
      <Suspense fallback={<Skeleton className="h-96 w-full rounded-xl" />}>
        <SourceCreateForm />
      </Suspense>
    </>
  );
}
