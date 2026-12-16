import type { Metadata } from "next";
import { ComingSoon } from "@/components/panel/coming-soon";
import { PageHeader } from "@/components/panel/page-header";

export const metadata: Metadata = { title: "Correo" };

export default function Page() {
  return (
    <>
      <PageHeader title="Correo" description="Correos de prueba y registro de envíos." />
      <ComingSoon stage="11.5" />
    </>
  );
}
