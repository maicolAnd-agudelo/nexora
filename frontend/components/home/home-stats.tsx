import { getHomeStats } from "@/lib/api/stats";
import { load } from "@/lib/api/load";
import { formatNumber } from "@/lib/format";
import { CardError, Skeleton } from "@/components/panel/section-card";

function Stat({ label, value, hint }: { label: string; value: number; hint?: string }) {
  return (
    <div className="rounded-xl border border-border bg-card px-5 py-4">
      <p className="text-sm text-muted-foreground">{label}</p>
      <p className="mt-1.5 text-3xl font-bold tabular-nums">{formatNumber(value)}</p>
      {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

const GRID = "grid grid-cols-2 gap-4 lg:grid-cols-4";

/** Las cuatro cifras de arriba de Inicio. */
export async function HomeStats() {
  const result = await load(getHomeStats);
  if (!result.ok) return <CardError message={result.error} />;
  const stats = result.data;

  return (
    <div className={GRID}>
      <Stat label="Titulares de hoy" value={stats.articles} hint="Edición en curso" />
      <Stat
        label="Feeds activos"
        value={stats.activeFeeds}
        hint={`${stats.sources} ${stats.sources === 1 ? "medio" : "medios"}`}
      />
      <Stat label="Suscriptores activos" value={stats.activeSubscribers} />
      <Stat label="En modo IA" value={stats.aiSubscribers} />
    </div>
  );
}

export function HomeStatsSkeleton() {
  return (
    <div className={GRID}>
      {[0, 1, 2, 3].map((key) => (
        <div key={key} className="rounded-xl border border-border bg-card px-5 py-4">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="mt-3 h-8 w-14" />
        </div>
      ))}
    </div>
  );
}
