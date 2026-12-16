import type { Metadata } from "next";
// Fuentes empaquetadas desde npm: no se descargan de Google ni al compilar ni al
// usar Nexora, así una instalación autoalojada funciona sin salir a internet.
import "@fontsource-variable/inter";
import "@fontsource-variable/newsreader";
import "@fontsource-variable/newsreader/wght-italic.css";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Nexora",
    template: "%s · Nexora",
  },
  description: "Titulares del día filtrados por palabras clave, en un correo a las 19:00.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className="h-full">
      <body className="flex min-h-full flex-col">{children}</body>
    </html>
  );
}
