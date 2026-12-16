"use client";

import { useState, type ReactNode } from "react";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { Brand } from "@/components/brand";
import { PanelNavList } from "@/components/panel/panel-nav";

/** Barra superior sin menú: se muestra mientras llega la URL (fallback del Suspense). */
export function MobileBarFallback() {
  return (
    <div className="border-b border-sidebar-border bg-sidebar lg:hidden">
      <div className="flex h-14 items-center px-4">
        <Brand />
      </div>
    </div>
  );
}

/** Barra superior en pantallas pequeñas, con el menú desplegable. */
export function MobileBar({ footer }: { footer?: ReactNode }) {
  const pathname = usePathname();
  // Se guarda la ruta en la que se abrió: al cambiar de página (también con
  // atrás/adelante) deja de coincidir y el menú queda cerrado sin un efecto.
  const [openedAt, setOpenedAt] = useState<string | null>(null);
  const open = openedAt === pathname;
  const setOpen = (value: boolean) => setOpenedAt(value ? pathname : null);

  return (
    <div className="border-b border-sidebar-border bg-sidebar lg:hidden">
      <div className="flex h-14 items-center justify-between px-4">
        <Brand />
        <button
          type="button"
          onClick={() => setOpen(!open)}
          aria-expanded={open}
          aria-controls="menu-movil"
          aria-label={open ? "Cerrar menú" : "Abrir menú"}
          className="flex size-11 items-center justify-center rounded-lg text-foreground hover:bg-muted"
        >
          {open ? <X className="size-5" /> : <Menu className="size-5" />}
        </button>
      </div>
      {open && (
        <div id="menu-movil" className="border-t border-sidebar-border px-3 py-4">
          <PanelNavList pathname={pathname} onNavigate={() => setOpen(false)} />
          {footer && <div className="mt-4 border-t border-sidebar-border pt-4">{footer}</div>}
        </div>
      )}
    </div>
  );
}
