"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowUpRight } from "lucide-react";
import { edicionNav, isActive, panelNav, type NavItem } from "@/lib/navigation";
import { cn } from "@/lib/utils";

function NavLink({
  item,
  active,
  onNavigate,
}: {
  item: NavItem;
  active: boolean;
  onNavigate?: () => void;
}) {
  const Icon = item.icon;
  return (
    <Link
      href={item.href}
      onClick={onNavigate}
      aria-current={active ? "page" : undefined}
      className={cn(
        "flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors",
        active
          ? "bg-sidebar-accent text-sidebar-accent-foreground"
          : "text-sidebar-foreground hover:bg-muted hover:text-foreground",
      )}
    >
      <Icon aria-hidden="true" className="size-4 shrink-0" />
      {item.label}
    </Link>
  );
}

type NavListProps = { pathname: string | null; onNavigate?: () => void };

/** El menú sin hooks: con pathname null no marca ninguna sección. */
export function PanelNavList({ pathname, onNavigate }: NavListProps) {
  return (
    <nav aria-label="Menú principal" className="flex flex-col gap-6">
      <ul className="flex flex-col gap-1">
        {panelNav.map((item) => (
          <li key={item.href}>
            <NavLink
              item={item}
              active={pathname !== null && isActive(pathname, item.href)}
              onNavigate={onNavigate}
            />
          </li>
        ))}
      </ul>

      <div className="flex flex-col gap-1">
        <p className="px-3 pb-1 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Noticias
        </p>
        <ul className="flex flex-col gap-1">
          {edicionNav.map((item) => (
            <li key={item.href}>
              <Link
                href={item.href}
                onClick={onNavigate}
                className="flex min-h-10 items-center gap-3 rounded-lg px-3 text-sm font-medium text-sidebar-foreground transition-colors hover:bg-muted hover:text-foreground"
              >
                <item.icon aria-hidden="true" className="size-4 shrink-0" />
                <span className="flex-1">{item.label}</span>
                <ArrowUpRight aria-hidden="true" className="size-3.5 text-muted-foreground" />
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </nav>
  );
}

/**
 * Menú con la sección actual marcada. usePathname lee la URL de la petición:
 * con Cache Components va dentro de un Suspense, con PanelNavList como fallback.
 */
export function PanelNav({ onNavigate }: { onNavigate?: () => void }) {
  return <PanelNavList pathname={usePathname()} onNavigate={onNavigate} />;
}
