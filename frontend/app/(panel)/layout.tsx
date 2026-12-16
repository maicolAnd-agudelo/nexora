import { Suspense } from "react";
import { Brand } from "@/components/brand";
import { MobileBar, MobileBarFallback } from "@/components/panel/mobile-bar";
import { PanelNav, PanelNavList } from "@/components/panel/panel-nav";
import { UserMenu, UserMenuSkeleton } from "@/components/panel/user-menu";

/**
 * Zona de configuración: menú lateral fijo y contenido a la derecha.
 *
 * Con Cache Components, lo que depende de cada petición va en Suspense: el
 * usuario (cookie) y la sección marcada en el menú (URL, por las rutas con
 * parámetros como /usuarios/[id]). Así el resto del panel se muestra al instante.
 */
export default function PanelLayout({ children }: LayoutProps<"/">) {
  const userMenu = (
    <Suspense fallback={<UserMenuSkeleton />}>
      <UserMenu />
    </Suspense>
  );

  return (
    <div className="flex min-h-full flex-1 flex-col lg:flex-row">
      <aside className="sticky top-0 hidden h-dvh w-60 shrink-0 flex-col gap-6 overflow-y-auto border-r border-sidebar-border bg-sidebar px-4 py-6 lg:flex">
        <Brand className="px-2" />
        <Suspense fallback={<PanelNavList pathname={null} />}>
          <PanelNav />
        </Suspense>
        <div className="mt-auto border-t border-sidebar-border pt-4">{userMenu}</div>
      </aside>

      <Suspense fallback={<MobileBarFallback />}>
        <MobileBar footer={userMenu} />
      </Suspense>

      <main className="min-w-0 flex-1 px-4 py-6 sm:px-8 sm:py-8">
        <div className="mx-auto flex w-full max-w-6xl flex-col gap-6">{children}</div>
      </main>
    </div>
  );
}
