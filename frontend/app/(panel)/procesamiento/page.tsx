import type { Metadata } from "next";
import { Suspense } from "react";
import { PageHeader } from "@/components/panel/page-header";
import { SectionCard } from "@/components/panel/section-card";
import { CollectPanel } from "@/components/processing/collect-panel";
import { RunHistory, RunHistorySkeleton } from "@/components/processing/run-history";
import { RunSection, RunSectionSkeleton } from "@/components/processing/run-section";

export const metadata: Metadata = { title: "Procesamiento" };

export default function ProcessingPage() {
  return (
    <>
      <PageHeader
        title="Procesamiento"
        description="Ensayos, procesamiento manual e historial de ejecuciones."
      />

      <Suspense fallback={<RunSectionSkeleton />}>
        <RunSection />
      </Suspense>

      <SectionCard
        title="Recolección manual"
        description="Trae ahora los titulares de la edición en curso. El worker también recolecta solo durante el día."
      >
        <CollectPanel />
      </SectionCard>

      <Suspense fallback={<RunHistorySkeleton />}>
        <RunHistory />
      </Suspense>
    </>
  );
}
