import type { Metadata } from "next";
import { Suspense } from "react";
import { KeywordTester } from "@/components/edicion/keyword-tester";
import { LabRunButton } from "@/components/edicion/lab-run-button";
import { SectionHeading } from "@/components/edicion/section-heading";
import { UserMatches } from "@/components/edicion/user-matches";
import { UserPicker } from "@/components/edicion/user-picker";
import { Skeleton } from "@/components/panel/section-card";
import { load } from "@/lib/api/load";
import { listMatches } from "@/lib/api/matching";
import { listUsers } from "@/lib/api/users";
import { MODE_LABELS } from "@/lib/user-labels";

export const metadata: Metadata = { title: "Laboratorio" };

type SearchParams = Promise<{ usuario?: string | string[] }>;

const plural = (count: number, one: string, many: string) => `${count} ${count === 1 ? one : many}`;

/** La URL (?usuario=) se lee dentro del Suspense, como pide Cache Components. */
async function Lab({ searchParams }: { searchParams: SearchParams }) {
  const { usuario } = await searchParams;
  const users = await load(() => listUsers());
  if (!users.ok) return <p className="border-l-4 border-brick pl-4 text-sm text-brick">{users.error}</p>;

  const subscribers = users.data
    .filter((user) => user.subscription)
    .sort((a, b) => a.name.localeCompare(b.name, "es"));
  if (subscribers.length === 0) {
    return <p className="font-serif text-lg text-muted-foreground">Ningún usuario tiene suscripción todavía.</p>;
  }

  const selected = subscribers.find((user) => user.id === usuario) ?? subscribers[0];
  const subscription = selected.subscription!;
  const matches = await load(() => listMatches(selected.id));
  const includeAI = subscribers.some((user) => user.enabled && user.subscription?.mode === "ai");

  return (
    <>
      <div className="flex flex-col gap-3">
        <UserPicker
          basePath="/laboratorio"
          selected={selected.id}
          users={subscribers.map((user) => ({
            id: user.id,
            label: `${user.name}${user.enabled ? "" : " (pausado)"} · ${MODE_LABELS[user.subscription!.mode]}`,
          }))}
        />
        <p className="text-sm text-muted-foreground">
          Modo {MODE_LABELS[subscription.mode].toLowerCase()} · umbral {subscription.threshold} ·{" "}
          {plural((subscription.keywords ?? []).length, "tema", "temas")} y{" "}
          {plural((subscription.exact_keywords ?? []).length, "nombre exacto", "nombres exactos")}.
        </p>
      </div>

      <LabRunButton includeAI={includeAI} />

      <section aria-labelledby="coincidencias" className="flex flex-col gap-4">
        <h2 id="coincidencias" className="font-serif text-3xl font-semibold">
          Lo que recibiría hoy
        </h2>
        {matches.ok ? (
          <UserMatches subscription={subscription} matches={matches.data} />
        ) : (
          <p className="border-l-4 border-brick pl-4 text-sm text-brick">{matches.error}</p>
        )}
      </section>

      <section aria-labelledby="probar-tema" className="flex flex-col gap-4 border-t border-ink pt-6">
        <div className="flex flex-col gap-1">
          <h2 id="probar-tema" className="font-serif text-3xl font-semibold">
            Probar un tema
          </h2>
          <p className="text-sm text-muted-foreground">
            Puntaje semántico de un tema contra los titulares de hoy, sin guardar nada. Sirve para elegir
            el umbral.
          </p>
        </div>
        <KeywordTester threshold={subscription.mode === "semantic" ? subscription.threshold : null} />
      </section>
    </>
  );
}

function LabSkeleton() {
  return (
    <div className="flex flex-col gap-4">
      <Skeleton className="h-10 w-80" />
      <Skeleton className="h-24 w-full" />
      <Skeleton className="h-64 w-full" />
    </div>
  );
}

export default function LabPage({ searchParams }: { searchParams: SearchParams }) {
  return (
    <>
      <SectionHeading
        kicker="Coincidencias"
        title="Laboratorio"
        lead="Qué noticias recibiría cada suscriptor con la edición actual, y cómo puntúa un tema antes de agregarlo."
      />
      <Suspense fallback={<LabSkeleton />}>
        <Lab searchParams={searchParams} />
      </Suspense>
    </>
  );
}
