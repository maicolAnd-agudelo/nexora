import { ChevronDown } from "lucide-react";
import { listRuns } from "@/lib/api/processing";
import { load } from "@/lib/api/load";
import { CardError, SectionCard, Skeleton } from "@/components/panel/section-card";
import { StepList } from "@/components/processing/step-list";
import { RunStatusBadge, describeRun } from "@/components/processing/run-summary";

const DESCRIPTION = "Últimas 20 ejecuciones, más nuevas primero. Se guardan 30 días.";

/** Historial de procesamientos; cada fila se despliega para ver sus pasos. */
export async function RunHistory({ timeZone }: { timeZone?: string }) {
  const result = await load(() => listRuns(20));

  return (
    <SectionCard title="Historial" description={DESCRIPTION}>
      {!result.ok ? (
        <CardError message={result.error} />
      ) : result.data.length === 0 ? (
        <p className="text-sm text-muted-foreground">Todavía no hay ejecuciones.</p>
      ) : (
        <ul className="flex flex-col">
          {result.data.map((run, index) => (
            <li key={run.id ?? `${run.started_at}-${index}`} className="border-t border-border first:border-t-0">
              <details className="group">
                <summary className="flex min-h-12 cursor-pointer list-none items-center gap-3 py-3 [&::-webkit-details-marker]:hidden">
                  <ChevronDown
                    aria-hidden="true"
                    className="size-4 shrink-0 text-muted-foreground transition-transform group-open:rotate-180"
                  />
                  <span className="min-w-0 flex-1 text-sm">{describeRun(run, timeZone)}</span>
                  <RunStatusBadge run={run} />
                </summary>
                <div className="pb-4 pl-7">
                  <StepList steps={run.steps ?? []} />
                  {run.error && <CardError message={run.error} />}
                </div>
              </details>
            </li>
          ))}
        </ul>
      )}
    </SectionCard>
  );
}

export function RunHistorySkeleton() {
  return (
    <SectionCard title="Historial" description={DESCRIPTION}>
      <div className="flex flex-col gap-3">
        {[0, 1, 2, 3].map((key) => (
          <Skeleton key={key} className="h-8 w-full" />
        ))}
      </div>
    </SectionCard>
  );
}
