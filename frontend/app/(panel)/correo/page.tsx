import type { Metadata } from "next";
import { Suspense } from "react";
import { PageHeader } from "@/components/panel/page-header";
import { CardError, SectionCard, Skeleton } from "@/components/panel/section-card";
import { DeliveryLog } from "@/components/mail/delivery-log";
import { TestEmailForm } from "@/components/mail/test-email-form";
import { listDeliveries } from "@/lib/api/deliveries";
import { load } from "@/lib/api/load";
import { getSchedule } from "@/lib/api/processing";
import { listUsers } from "@/lib/api/users";
import { getCurrentUser } from "@/lib/auth/current-user";

export const metadata: Metadata = { title: "Correo" };

async function MailSections() {
  const [me, users, schedule] = await Promise.all([
    getCurrentUser(),
    load(() => listUsers()),
    load(getSchedule),
  ]);
  const allUsers = users.ok ? users.data : [];
  const recipients = allUsers
    .filter((user) => user.subscription)
    .map((user) => ({ id: user.id, name: user.name, email: user.email }));
  const names = Object.fromEntries(allUsers.map((user) => [user.id, user.name]));

  // El registro arranca en la última edición cerrada: la que se envió a las 19:00.
  const edition = schedule.ok ? schedule.data.closed_edition : null;
  const deliveries = edition ? await load(() => listDeliveries(edition)) : null;

  return (
    <>
      <SectionCard
        title="Correo de prueba"
        description="Comprueba la configuración SMTP del .env o mira cómo le llega el correo a un usuario."
      >
        <TestEmailForm defaultTo={me.email} users={recipients} />
      </SectionCard>

      <SectionCard
        title="Registro de envíos"
        description="Qué pasó con el correo de cada usuario en una edición. Se guarda 30 días."
      >
        {edition && deliveries && schedule.ok ? (
          <DeliveryLog
            initialEdition={edition}
            initial={deliveries}
            maxEdition={schedule.data.current_edition}
            names={names}
          />
        ) : (
          <CardError message={schedule.ok ? "No se pudo cargar el registro." : schedule.error} />
        )}
      </SectionCard>
    </>
  );
}

function MailSkeleton() {
  return (
    <>
      {[0, 1].map((key) => (
        <div key={key} className="flex flex-col gap-3 rounded-xl border border-border bg-card p-6">
          <Skeleton className="h-5 w-40" />
          <Skeleton className="h-24 w-full" />
        </div>
      ))}
    </>
  );
}

export default function MailPage() {
  return (
    <>
      <PageHeader title="Correo" description="Correos de prueba y registro de envíos." />
      <Suspense fallback={<MailSkeleton />}>
        <MailSections />
      </Suspense>
    </>
  );
}
