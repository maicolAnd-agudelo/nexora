import type { Metadata } from "next";
import { ComingSoon } from "@/components/panel/coming-soon";
import { PageHeader } from "@/components/panel/page-header";

export const metadata: Metadata = { title: { absolute: "Nexora" } };

export default function Page() {
  return (
    <>
      <PageHeader title="Inicio" description="Estado de la edición en curso y del último procesamiento." />
      <ComingSoon stage="11.2" />
    </>
  );
}
