import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { EmailFrame } from "@/components/edicion/email-frame";
import { SectionHeading } from "@/components/edicion/section-heading";
import { UserPicker } from "@/components/edicion/user-picker";
import { Skeleton } from "@/components/panel/section-card";
import { previewEmail } from "@/lib/api/deliveries";
import { load } from "@/lib/api/load";
import { listUsers } from "@/lib/api/users";
import { MODE_LABELS } from "@/lib/user-labels";
import { cn } from "@/lib/utils";

export const metadata: Metadata = { title: "Vista previa del correo" };

type SearchParams = Promise<{ usuario?: string | string[]; formato?: string | string[] }>;

async function Preview({ searchParams }: { searchParams: SearchParams }) {
  const { usuario, formato } = await searchParams;
  const asText = formato === "texto";
  const users = await load(() => listUsers());
  if (!users.ok) return <p className="border-l-4 border-brick pl-4 text-sm text-brick">{users.error}</p>;

  const subscribers = users.data
    .filter((user) => user.subscription)
    .sort((a, b) => a.name.localeCompare(b.name, "es"));
  if (subscribers.length === 0) {
    return <p className="font-serif text-lg text-muted-foreground">Ningún usuario tiene suscripción todavía.</p>;
  }

  const selected = subscribers.find((user) => user.id === usuario) ?? subscribers[0];
  const email = await load(() => previewEmail(selected.id, asText));
  const tab = (text: boolean) =>
    `/vista-previa?usuario=${selected.id}${text ? "&formato=texto" : ""}`;

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <UserPicker
          basePath="/vista-previa"
          selected={selected.id}
          extra={asText ? "&formato=texto" : ""}
          users={subscribers.map((user) => ({
            id: user.id,
            label: `${user.name} · ${MODE_LABELS[user.subscription!.mode]}`,
          }))}
        />
        <nav aria-label="Formato" className="flex gap-5 text-sm font-medium">
          {[false, true].map((text) => (
            <Link
              key={String(text)}
              href={tab(text)}
              aria-current={asText === text ? "page" : undefined}
              className={cn("min-h-10 content-center", asText === text ? "text-brick underline underline-offset-4" : "hover:text-brick")}
            >
              {text ? "Texto plano" : "HTML"}
            </Link>
          ))}
        </nav>
      </div>

      <p className="text-sm text-muted-foreground">
        Se arma con las coincidencias guardadas de hoy. Si no ves noticias, calcúlalas en el{" "}
        <Link href={`/laboratorio?usuario=${selected.id}`} className="font-medium text-foreground underline underline-offset-4 hover:text-brick">
          Laboratorio
        </Link>
        . Para recibirlo en tu bandeja, usa el correo de prueba en Correo.
      </p>

      {!email.ok ? (
        <p className="border-l-4 border-brick pl-4 text-sm text-brick">{email.error}</p>
      ) : asText ? (
        <pre className="max-h-[80vh] overflow-auto border border-ink bg-card p-5 font-mono text-sm leading-relaxed whitespace-pre-wrap">
          {email.data}
        </pre>
      ) : (
        <EmailFrame html={email.data} title={`Correo de ${selected.name}`} />
      )}
    </>
  );
}

export default function PreviewPage({ searchParams }: { searchParams: SearchParams }) {
  return (
    <>
      <SectionHeading
        kicker="Correo"
        title="Vista previa del correo"
        lead="El correo de un suscriptor tal como lo recibiría hoy a las 19:00."
      />
      <Suspense fallback={<Skeleton className="h-[32rem] w-full" />}>
        <Preview searchParams={searchParams} />
      </Suspense>
    </>
  );
}
