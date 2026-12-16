import Link from "next/link";
import { getLastRun } from "@/lib/api/processing";
import { load } from "@/lib/api/load";
import { formatDateTime, formatDuration, formatEdition } from "@/lib/format";
import { RUN_STATUS, TRIGGER_LABELS } from "@/lib/processing-labels";
import { StatusBadge } from "@/components/status-badge";
import { StepList } from "@/components/processing/step-list";
import { CardError, SectionCard, Skeleton } from "@/components/panel/section-card";

const historyLink = (
  <Link href="/procesamiento" className="text-sm font-semibold text-primary hover:underline">
    Ver historial
  </Link>
);

/** El procesamiento más reciente, con sus pasos. */
export async function LastRun() {
  const result = await load(getLastRun);
  if (!result.ok) {
    return (
      <SectionCard title="Último procesamiento" className="min-w-0 flex-[999_1_28rem]">
        <CardError message={result.error} />
      </SectionCard>
    );
  }

  const run = result.data;
  if (!run) {
    return (
      <SectionCard title="Último procesamiento" action={historyLink} className="min-w-0 flex-[999_1_28rem]">
        <p className="text-sm text-muted-foreground">
          Todavía no se ha procesado ninguna edición. El primero será a las 19:00, o puedes hacer un
          ensayo desde Procesamiento.
        </p>
      </SectionCard>
    );
  }

  const status = RUN_STATUS[run.status ?? "running"];
  const duration = formatDuration(run.started_at, run.finished_at);
  const description = [
    run.dry_run ? "Ensayo" : TRIGGER_LABELS[run.trigger],
    `edición del ${formatEdition(run.edition, false)}`,
    formatDateTime(run.started_at),
    duration,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <SectionCard
      title="Último procesamiento"
      description={description}
      action={<StatusBadge {...status} />}
      className="min-w-0 flex-[999_1_28rem]"
    >
      <StepList steps={run.steps ?? []} />
      {run.error && <CardError message={run.error} />}
      <div>{historyLink}</div>
    </SectionCard>
  );
}

export function LastRunSkeleton() {
  return (
    <SectionCard title="Último procesamiento" className="min-w-0 flex-[999_1_28rem]">
      <div className="flex flex-col gap-3">
        {[0, 1, 2, 3, 4].map((key) => (
          <Skeleton key={key} className="h-6 w-full" />
        ))}
      </div>
    </SectionCard>
  );
}
