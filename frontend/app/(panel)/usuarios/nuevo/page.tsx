import type { Metadata } from "next";
import { BackLink } from "@/components/panel/back-link";
import { PageHeader } from "@/components/panel/page-header";
import { UserCreateForm } from "@/components/users/user-create-form";

export const metadata: Metadata = { title: "Nuevo usuario" };

export default function NewUserPage() {
  return (
    <>
      <div className="flex flex-col gap-2">
        <BackLink href="/usuarios" label="Usuarios" />
        <PageHeader title="Nuevo usuario" description="Un administrador entra al panel; un suscriptor solo recibe el correo." />
      </div>
      <UserCreateForm />
    </>
  );
}
