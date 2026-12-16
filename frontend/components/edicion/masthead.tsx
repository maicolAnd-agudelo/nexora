"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { edicionNav, isActive } from "@/lib/navigation";
import { cn } from "@/lib/utils";

/** Cabecera de periódico: filete grueso, nombre en serifa y secciones debajo. */
export function Masthead() {
  const pathname = usePathname();

  return (
    <header className="flex flex-col gap-3">
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs font-medium uppercase tracking-[0.08em] text-muted-foreground">
        <Link
          href="/"
          className="inline-flex min-h-11 items-center gap-1.5 text-foreground hover:text-brick"
        >
          <ArrowLeft aria-hidden="true" className="size-3.5" />
          Volver al panel
        </Link>
        <span>Edición en curso</span>
      </div>

      <div className="border-y border-ink py-2 [border-top-width:3px]">
        <p className="text-center font-serif text-5xl font-bold leading-none tracking-tight sm:text-7xl">
          <Link href="/edicion">Nexora</Link>
        </p>
      </div>

      <nav aria-label="Secciones" className="border-b border-ink pb-1">
        <ul className="flex flex-wrap justify-center gap-x-7">
          {edicionNav.map((item) => {
            const active = isActive(pathname, item.href);
            return (
              <li key={item.href}>
                <Link
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "inline-flex min-h-11 items-center text-sm font-medium",
                    active ? "font-semibold text-brick" : "text-foreground hover:text-brick",
                  )}
                >
                  {item.label}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>
    </header>
  );
}
