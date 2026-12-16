import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";
import { UserPlus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/panel/page-header";
import { CardError, Skeleton } from "@/components/panel/section-card";
import { UserList } from "@/components/users/user-list";
import { listUsers } from "@/lib/api/users";
import { load } from "@/lib/api/load";
import { getCurrentUser } from "@/lib/auth/current-user";

export const metadata: Metadata = { title: "Usuarios" };

async function UsersSection() {
  const [users, me] = await Promise.all([
    load(() => listUsers()),
    getCurrentUser(),
  ]);
  if (!users.ok) return <CardError message={users.error} />;
  return <UserList users={users.data} currentUserId={me.id} />;
}

function UsersSkeleton() {
  return (
    <div className="flex flex-col gap-4">
      <Skeleton className="h-11 w-80" />
      <div className="flex flex-col gap-3 rounded-xl border border-border bg-card p-5">
        {[0, 1, 2, 3].map((key) => (
          <Skeleton key={key} className="h-10 w-full" />
        ))}
      </div>
    </div>
  );
}

export default function UsersPage() {
  return (
    <>
      <PageHeader
        title="Usuarios"
        description="Administradores y suscriptores, con sus palabras clave."
        actions={
          <Button asChild className="h-10">
            <Link href="/usuarios/nuevo">
              <UserPlus aria-hidden="true" />
              Nuevo usuario
            </Link>
          </Button>
        }
      />
      <Suspense fallback={<UsersSkeleton />}>
        <UsersSection />
      </Suspense>
    </>
  );
}
