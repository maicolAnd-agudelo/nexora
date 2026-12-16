import type { Metadata } from "next";
import { ComingSoon } from "@/components/panel/coming-soon";
import { PageHeader } from "@/components/panel/page-header";

export const metadata: Metadata = { title: "Usuarios" };

export default function Page() {
  return (
    <>
      <PageHeader title="Usuarios" description="Administradores y suscriptores, con sus palabras clave." />
      <ComingSoon stage="11.3" />
    </>
  );
}
