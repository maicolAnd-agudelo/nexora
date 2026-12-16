import type { Metadata } from "next";
import { ComingSoon } from "@/components/panel/coming-soon";
import { PageHeader } from "@/components/panel/page-header";

export const metadata: Metadata = { title: "Fuentes" };

export default function Page() {
  return (
    <>
      <PageHeader title="Fuentes" description="Medios, feeds y selector para extraer la noticia completa." />
      <ComingSoon stage="11.4" />
    </>
  );
}
