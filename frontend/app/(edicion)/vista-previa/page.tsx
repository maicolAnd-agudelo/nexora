import type { Metadata } from "next";
import { SectionHeading } from "@/components/edicion/section-heading";

export const metadata: Metadata = { title: "Vista previa del correo" };

export default function Page() {
  return (
    <>
      <SectionHeading kicker="Correo" title="Vista previa del correo" lead="El correo de un usuario tal como lo recibiría hoy." />
      <p className="border-t border-ink pt-4 text-sm text-muted-foreground">
        Esta pantalla llega en la etapa 11.5.
      </p>
    </>
  );
}
