import type { Metadata } from "next";
import { SectionHeading } from "@/components/edicion/section-heading";

export const metadata: Metadata = { title: "Edición del día" };

export default function Page() {
  return (
    <>
      <SectionHeading kicker="Titulares" title="Edición del día" lead="Todo lo que se ha recolectado desde las 19:00 de ayer, ordenado por sección." />
      <p className="border-t border-ink pt-4 text-sm text-muted-foreground">
        Esta pantalla llega en la etapa 11.5.
      </p>
    </>
  );
}
