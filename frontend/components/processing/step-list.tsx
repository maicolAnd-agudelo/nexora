import type { components } from "@/lib/api/schema";
import { formatDuration } from "@/lib/format";
import {
  STEP_LABELS,
  STEP_STATUS,
  describeSummary,
} from "@/lib/processing-labels";
import { StatusBadge } from "@/components/status-badge";

type ProcessingStep = components["schemas"]["ProcessingStep"];

/** Los pasos de un procesamiento: nombre, resumen, duración, estado y error. */
export function StepList({ steps }: { steps: ProcessingStep[] }) {
  if (steps.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">
        Este procesamiento no registró pasos.
      </p>
    );
  }

  return (
    <ol className="flex flex-col">
      {steps.map((step) => {
        const status = STEP_STATUS[step.status ?? "pending"];
        const summary = describeSummary(step.name, step.summary);
        const duration = formatDuration(step.started_at, step.finished_at);
        return (
          <li
            key={step.name}
            className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-4 gap-y-1 border-t border-border py-3 first:border-t-0 sm:grid-cols-[9rem_minmax(0,1fr)_auto]"
          >
            <span className="text-sm font-semibold sm:col-start-1">
              {STEP_LABELS[step.name]}
            </span>
            <span className="col-span-2 row-start-2 text-sm text-muted-foreground sm:col-span-1 sm:col-start-2 sm:row-start-1">
              {summary ??
                (step.status === "skipped" ? "No aplica." : "Terminado.")}
              {duration && <span className="text-xs"> · {duration}</span>}
            </span>
            <StatusBadge
              {...status}
              className="col-start-2 row-start-1 self-start justify-self-end sm:col-start-3"
            />
            {step.error && (
              <p className="col-span-2 rounded-md bg-muted px-3 py-2 text-xs leading-relaxed text-foreground sm:col-span-3">
                {step.error}
              </p>
            )}
          </li>
        );
      })}
    </ol>
  );
}
