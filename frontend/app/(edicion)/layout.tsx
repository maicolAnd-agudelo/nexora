import { Masthead } from "@/components/edicion/masthead";

/** Zona de noticias: tema editorial (.edicion) con cabecera de periódico. */
export default function EdicionLayout({ children }: LayoutProps<"/">) {
  return (
    <div className="edicion flex flex-1 flex-col">
      <div className="mx-auto flex w-full max-w-6xl flex-1 flex-col gap-8 px-4 pt-4 pb-12 sm:px-6">
        <Masthead />
        <main className="flex flex-col gap-8">{children}</main>
      </div>
    </div>
  );
}
