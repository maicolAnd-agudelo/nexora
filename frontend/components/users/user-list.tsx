"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { ChevronRight, Search } from "lucide-react";
import { Input } from "@/components/ui/input";
import { StatusBadge } from "@/components/status-badge";
import type { components } from "@/lib/api/schema";
import { MODE_LABELS, ROLE_LABELS } from "@/lib/user-labels";
import { cn } from "@/lib/utils";

type User = components["schemas"]["UserResponse"];
type Filter = "all" | "admin" | "subscriber";

const FILTERS: { value: Filter; label: string }[] = [
  { value: "all", label: "Todos" },
  { value: "admin", label: "Administradores" },
  { value: "subscriber", label: "Suscriptores" },
];

const normalize = (text: string) =>
  text.toLocaleLowerCase("es").normalize("NFD").replace(/\p{Diacritic}/gu, "");

/** Lista filtrable por rol y buscable por nombre o correo. */
export function UserList({ users, currentUserId }: { users: User[]; currentUserId: string }) {
  const [filter, setFilter] = useState<Filter>("all");
  const [query, setQuery] = useState("");

  const visible = useMemo(() => {
    const q = normalize(query.trim());
    return users
      .filter((user) => filter === "all" || user.role === filter)
      .filter((user) => !q || normalize(`${user.name} ${user.email}`).includes(q))
      .sort((a, b) => a.name.localeCompare(b.name, "es"));
  }, [users, filter, query]);

  const counts = {
    all: users.length,
    admin: users.filter((user) => user.role === "admin").length,
    subscriber: users.filter((user) => user.role === "subscriber").length,
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="group" aria-label="Filtrar por rol" className="flex flex-wrap gap-1 rounded-lg bg-muted p-1">
          {FILTERS.map((option) => (
            <button
              key={option.value}
              type="button"
              aria-pressed={filter === option.value}
              onClick={() => setFilter(option.value)}
              className={cn(
                "min-h-9 rounded-md px-3 text-sm font-medium text-muted-foreground transition-colors hover:text-foreground",
                filter === option.value && "bg-card text-foreground shadow-xs",
              )}
            >
              {option.label} <span className="tabular-nums text-muted-foreground">{counts[option.value]}</span>
            </button>
          ))}
        </div>
        <div className="relative w-full sm:w-72">
          <Search aria-hidden="true" className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Buscar por nombre o correo"
            aria-label="Buscar usuarios"
            className="h-10 pl-9"
          />
        </div>
      </div>

      <div className="overflow-hidden rounded-xl border border-border bg-card">
        <div className="hidden grid-cols-[minmax(0,2fr)_8rem_7rem_minmax(0,1.4fr)_1.5rem] gap-4 border-b border-border bg-muted/50 px-5 py-2.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground md:grid">
          <span>Usuario</span>
          <span>Rol</span>
          <span>Estado</span>
          <span>Suscripción</span>
          <span />
        </div>

        {visible.length === 0 ? (
          <p className="px-5 py-8 text-center text-sm text-muted-foreground">
            {users.length === 0 ? "Todavía no hay usuarios." : "Ningún usuario coincide con la búsqueda."}
          </p>
        ) : (
          <ul>
            {visible.map((user) => {
              const subscription = user.subscription;
              const words = subscription
                ? (subscription.keywords?.length ?? 0) + (subscription.exact_keywords?.length ?? 0)
                : 0;
              return (
                <li key={user.id} className="border-b border-border last:border-b-0">
                  <Link
                    href={`/usuarios/${user.id}`}
                    className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 px-5 py-4 transition-colors hover:bg-muted/50 md:grid-cols-[minmax(0,2fr)_8rem_7rem_minmax(0,1.4fr)_1.5rem]"
                  >
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-semibold">
                        {user.name}
                        {user.id === currentUserId && <span className="font-normal text-muted-foreground"> (tú)</span>}
                      </span>
                      <span className="block truncate text-sm text-muted-foreground">{user.email}</span>
                    </span>
                    <span className="hidden text-sm md:block">{ROLE_LABELS[user.role]}</span>
                    <span className="col-start-2 row-start-1 md:col-start-auto md:row-start-auto">
                      <StatusBadge
                        label={user.enabled ? "Activo" : "Pausado"}
                        tone={user.enabled ? "success" : "neutral"}
                      />
                    </span>
                    <span className="col-span-2 text-sm text-muted-foreground md:col-span-1">
                      <span className="md:hidden">{ROLE_LABELS[user.role]} · </span>
                      {subscription
                        ? `${MODE_LABELS[subscription.mode]} · umbral ${subscription.threshold} · ${words} ${words === 1 ? "palabra" : "palabras"}`
                        : "No recibe el correo"}
                    </span>
                    <ChevronRight aria-hidden="true" className="hidden size-4 text-muted-foreground md:block" />
                  </Link>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}
