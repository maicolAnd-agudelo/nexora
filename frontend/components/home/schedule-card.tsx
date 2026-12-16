import { getSchedule } from "@/lib/api/processing";
import { load } from "@/lib/api/load";
import { formatDateTime, formatEdition } from "@/lib/format";
import { CardError, SectionCard, Skeleton } from "@/components/panel/section-card";

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-baseline justify-between gap-4 text-sm">
      <dt className="text-muted-foreground">{label}</dt>
      <dd className="text-right font-semibold">{value}</dd>
    </div>
  );
}

/** Próximo procesamiento, próximas recolecciones y reintentos pendientes. */
export async function ScheduleCard() {
  const result = await load(getSchedule);
  if (!result.ok) {
    return (
      <SectionCard title="Próximas tareas">
        <CardError message={result.error} />
      </SectionCard>
    );
  }
  const schedule = result.data;
  const tz = schedule.timezone;
  const [nextCollection] = schedule.next_collections;

  return (
    <SectionCard
      title="Próximas tareas"
      description={`Edición en curso: ${formatEdition(schedule.current_edition)}`}
    >
      <dl className="flex flex-col gap-2.5">
        <Row label="Procesamiento" value={formatDateTime(schedule.next_processing, tz)} />
        <Row
          label="Próxima recolección"
          value={nextCollection ? formatDateTime(nextCollection, tz) : "Ninguna"}
        />
        <Row
          label="Reintentos de correo"
          value={schedule.pending_retries > 0 ? String(schedule.pending_retries) : "Ninguno"}
        />
      </dl>
      <p className="text-xs text-muted-foreground">
        Horario según la configuración ({tz}). El worker debe estar encendido para cumplirlo.
      </p>
    </SectionCard>
  );
}

export function ScheduleCardSkeleton() {
  return (
    <SectionCard title="Próximas tareas">
      <div className="flex flex-col gap-3">
        <Skeleton className="h-5 w-full" />
        <Skeleton className="h-5 w-full" />
        <Skeleton className="h-5 w-2/3" />
      </div>
    </SectionCard>
  );
}
