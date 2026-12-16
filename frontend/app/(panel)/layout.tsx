import { Suspense } from "react";
import { Brand } from "@/components/brand";
import { MobileBar } from "@/components/panel/mobile-bar";
import { PanelNav } from "@/components/panel/panel-nav";
import { UserMenu, UserMenuSkeleton } from "@/components/panel/user-menu";

/** Zona de configuración: menú lateral fijo y contenido a la derecha. */
export default function PanelLayout({ children }: LayoutProps<"/">) {
  // El usuario sale de la cookie de cada petición: con Cache Components va en
  // Suspense, así el resto del panel se muestra al instante.
  const userMenu = (
    <Suspense fallback={<UserMenuSkeleton />}>
      <UserMenu />
    </Suspense>
  );

  return (
    <div className="flex min-h-full flex-1 flex-col lg:flex-row">
      <aside className="sticky top-0 hidden h-dvh w-60 shrink-0 flex-col gap-6 overflow-y-auto border-r border-sidebar-border bg-sidebar px-4 py-6 lg:flex">
        <Brand className="px-2" />
        <PanelNav />
        <div className="mt-auto border-t border-sidebar-border pt-4">{userMenu}</div>
      </aside>

      <MobileBar footer={userMenu} />

      <main className="min-w-0 flex-1 px-4 py-6 sm:px-8 sm:py-8">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-6">{children}</div>
      </main>
    </div>
  );
}
