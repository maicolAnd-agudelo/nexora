import type { components } from "@/lib/api/schema";
import { formatDateTime, formatDuration, formatEdition } from "@/lib/format";
import { RUN_STATUS, TRIGGER_LABELS } from "@/lib/processing-labels";
import { StatusBadge } from "@/components/status-badge";

type ProcessingRun = components["schemas"]["ProcessingRun"];

/** "Ensayo · edición del 15 de diciembre · 15 dic, 12:03 p. m. · 4 min" */
export function describeRun(run: ProcessingRun, timeZone?: string): string {
  return [
    run.dry_run ? "Ensayo" : TRIGGER_LABELS[run.trigger],
    `edición del ${formatEdition(run.edition, false)}`,
    formatDateTime(run.started_at, timeZone),
    formatDuration(run.started_at, run.finished_at),
  ]
    .filter(Boolean)
    .join(" · ");
}

export function RunStatusBadge({ run }: { run: ProcessingRun }) {
  return <StatusBadge {...RUN_STATUS[run.status ?? "running"]} />;
}
