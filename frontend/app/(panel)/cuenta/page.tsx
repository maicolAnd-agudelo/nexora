import type { Metadata } from "next";
import { Suspense } from "react";
import { PasswordForm } from "@/components/account/password-form";
import { SessionsPanel } from "@/components/account/sessions-panel";
import { PageHeader } from "@/components/panel/page-header";
import { SectionCard, Skeleton } from "@/components/panel/section-card";
import { UserDetailsForm } from "@/components/users/user-details-form";
import { getCurrentUser } from "@/lib/auth/current-user";

export const metadata: Metadata = { title: "Mi cuenta" };

async function AccountDetails() {
  const me = await getCurrentUser();
  return <UserDetailsForm userId={me.id} defaults={{ name: me.name, email: me.email }} />;
}

export default function AccountPage() {
  return (
    <>
      <PageHeader title="Mi cuenta" description="Tus datos, tu contraseña y tus sesiones." />

      <SectionCard
        title="Datos"
        description="Con este correo inicias sesión. Si recibes el correo diario, tu suscripción se edita en Usuarios."
      >
        <Suspense fallback={<Skeleton className="h-24 w-full" />}>
          <AccountDetails />
        </Suspense>
      </SectionCard>

      <SectionCard title="Contraseña">
        <PasswordForm />
      </SectionCard>

      <SectionCard title="Sesiones">
        <SessionsPanel />
      </SectionCard>
    </>
  );
}
