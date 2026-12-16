import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { notFound } from "next/navigation";
import { Mail } from "lucide-react";
import { BackLink } from "@/components/panel/back-link";
import { PageHeader } from "@/components/panel/page-header";
import { SectionCard, Skeleton } from "@/components/panel/section-card";
import { StatusBadge } from "@/components/status-badge";
import { SubscriptionForm } from "@/components/users/subscription-form";
import { UserActions } from "@/components/users/user-actions";
import { UserDetailsForm } from "@/components/users/user-details-form";
import { ApiError } from "@/lib/api/server";
import { getUser, type User } from "@/lib/api/users";
import { getCurrentUser } from "@/lib/auth/current-user";
import { ROLE_LABELS } from "@/lib/user-labels";

export const metadata: Metadata = { title: "Usuario" };

async function findUser(id: string): Promise<User> {
  try {
    return await getUser(id);
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
}

/** El id llega en params: con Cache Components se lee dentro del Suspense. */
async function UserDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const [user, me] = await Promise.all([findUser(id), getCurrentUser()]);
  const isSelf = user.id === me.id;
  const subscription = user.subscription
    ? {
        keywords: user.subscription.keywords ?? [],
        exact_keywords: user.subscription.exact_keywords ?? [],
        threshold: user.subscription.threshold,
        mode: user.subscription.mode,
      }
    : null;

  return (
    <>
      <PageHeader
        title={isSelf ? `${user.name} (tú)` : user.name}
        description={`${ROLE_LABELS[user.role]} · ${user.email}`}
        actions={
          <StatusBadge label={user.enabled ? "Activo" : "Pausado"} tone={user.enabled ? "success" : "neutral"} />
        }
      />

      <SectionCard title="Datos">
        <UserDetailsForm userId={user.id} defaults={{ name: user.name, email: user.email }} />
      </SectionCard>

      <SectionCard
        title="Suscripción"
        description={
          subscription
            ? "Qué noticias recibe en el correo de las 19:00."
            : "Este administrador no recibe el correo diario. Crea una suscripción para que lo reciba."
        }
        action={
          subscription && (
            <Link
              href={`/vista-previa?usuario=${user.id}`}
              className="inline-flex min-h-10 items-center gap-1.5 text-sm font-semibold text-primary hover:underline"
            >
              <Mail aria-hidden="true" className="size-4" />
              Ver su correo de hoy
            </Link>
          )
        }
      >
        {/* key: si se crea o se quita la suscripción, el formulario empieza de nuevo. */}
        <SubscriptionForm key={subscription ? "con" : "sin"} userId={user.id} current={subscription} />
      </SectionCard>

      <SectionCard title="Acciones">
        <UserActions
          user={{
            id: user.id,
            name: user.name,
            role: user.role,
            enabled: user.enabled,
            hasSubscription: Boolean(user.subscription),
          }}
          isSelf={isSelf}
        />
      </SectionCard>
    </>
  );
}

function UserDetailSkeleton() {
  return (
    <>
      <Skeleton className="h-8 w-64" />
      {[0, 1, 2].map((key) => (
        <div key={key} className="flex flex-col gap-3 rounded-xl border border-border bg-card p-6">
          <Skeleton className="h-5 w-32" />
          <Skeleton className="h-10 w-full" />
        </div>
      ))}
    </>
  );
}

export default function UserPage({ params }: { params: Promise<{ id: string }> }) {
  return (
    <>
      <BackLink href="/usuarios" label="Usuarios" />
      <Suspense fallback={<UserDetailSkeleton />}>
        <UserDetail params={params} />
      </Suspense>
    </>
  );
}
