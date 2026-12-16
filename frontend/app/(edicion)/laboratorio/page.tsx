import type { Metadata } from "next";
import { SectionHeading } from "@/components/edicion/section-heading";

export const metadata: Metadata = { title: "Laboratorio" };

export default function Page() {
  return (
    <>
      <SectionHeading kicker="Coincidencias" title="Laboratorio" lead="Qué noticias y qué resúmenes recibiría cada suscriptor con la edición actual." />
      <p className="border-t border-ink pt-4 text-sm text-muted-foreground">
        Esta pantalla llega en la etapa 11.5.
      </p>
    </>
  );
}
