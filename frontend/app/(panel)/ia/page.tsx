import type { Metadata } from "next";
import { ComingSoon } from "@/components/panel/coming-soon";
import { PageHeader } from "@/components/panel/page-header";

export const metadata: Metadata = { title: "IA" };

export default function Page() {
  return (
    <>
      <PageHeader title="IA" description="Conexión con Ollama, modelo y parámetros del modo IA." />
      <ComingSoon stage="11.5" />
    </>
  );
}
