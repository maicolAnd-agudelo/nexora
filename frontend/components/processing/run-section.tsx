import { getSchedule } from "@/lib/api/processing";
import { load } from "@/lib/api/load";
import { formatEdition } from "@/lib/format";
import { CardError, SectionCard, Skeleton } from "@/components/panel/section-card";
import { RunPanel } from "@/components/processing/run-panel";

const TITLE = "Procesar una edición";

/** Lee las ediciones del horario y arma el panel de ejecución. */
export async function RunSection() {
  const result = await load(getSchedule);
  if (!result.ok) {
    return (
      <SectionCard title={TITLE}>
        <CardError message={result.error} />
      </SectionCard>
    );
  }
  const schedule = result.data;

  return (
    <SectionCard
      title={TITLE}
      description={`Por defecto, la última edición cerrada: ${formatEdition(schedule.closed_edition)}.`}
    >
      <RunPanel
        currentEdition={schedule.current_edition}
        closedEdition={schedule.closed_edition}
        timeZone={schedule.timezone}
      />
    </SectionCard>
  );
}

export function RunSectionSkeleton() {
  return (
    <SectionCard title={TITLE}>
      <div className="flex gap-3">
        <Skeleton className="h-10 w-48" />
        <Skeleton className="h-10 w-36" />
        <Skeleton className="h-10 w-40" />
      </div>
    </SectionCard>
  );
}
