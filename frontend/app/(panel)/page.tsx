import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { Workflow } from "lucide-react";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/panel/page-header";
import { HomeStats, HomeStatsSkeleton } from "@/components/home/home-stats";
import { LastRun, LastRunSkeleton } from "@/components/home/last-run";
import { ScheduleCard, ScheduleCardSkeleton } from "@/components/home/schedule-card";
import { AIStatusCard, AIStatusCardSkeleton } from "@/components/home/ai-status-card";

export const metadata: Metadata = { title: { absolute: "Nexora" } };

/**
 * Cada bloque carga por separado: si Ollama tarda en responder, el resto de la
 * pantalla no lo espera.
 */
export default function HomePage() {
  return (
    <>
      <PageHeader
        title="Inicio"
        description="Estado de la edición en curso y del último procesamiento."
        actions={
          <Button asChild className="h-10">
            <Link href="/procesamiento">
              <Workflow aria-hidden="true" />
              Ir a Procesamiento
            </Link>
          </Button>
        }
      />

      <Suspense fallback={<HomeStatsSkeleton />}>
        <HomeStats />
      </Suspense>

      <div className="flex flex-wrap items-start gap-6">
        <Suspense fallback={<LastRunSkeleton />}>
          <LastRun />
        </Suspense>

        <div className="flex min-w-0 flex-[1_1_18rem] flex-col gap-6">
          <Suspense fallback={<ScheduleCardSkeleton />}>
            <ScheduleCard />
          </Suspense>
          <Suspense fallback={<AIStatusCardSkeleton />}>
            <AIStatusCard />
          </Suspense>
        </div>
      </div>
    </>
  );
}
