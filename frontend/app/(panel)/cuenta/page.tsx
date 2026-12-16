import type { Metadata } from "next";
import { ComingSoon } from "@/components/panel/coming-soon";
import { PageHeader } from "@/components/panel/page-header";

export const metadata: Metadata = { title: "Mi cuenta" };

export default function Page() {
  return (
    <>
      <PageHeader title="Mi cuenta" description="Tus datos y tu contraseña." />
      <ComingSoon stage="11.5" />
    </>
  );
}
