import type { Metadata } from "next";
import { ComingSoon } from "@/components/panel/coming-soon";
import { PageHeader } from "@/components/panel/page-header";

export const metadata: Metadata = { title: "Procesamiento" };

export default function Page() {
  return (
    <>
      <PageHeader title="Procesamiento" description="Ensayos, procesamiento manual e historial de ejecuciones." />
      <ComingSoon stage="11.2" />
    </>
  );
}
