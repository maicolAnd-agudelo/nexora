"use client";

import { useRouter } from "next/navigation";
import { useTransition } from "react";
import { Loader2 } from "lucide-react";

type Option = { id: string; label: string };

/** Elige el suscriptor y lo guarda en la URL (?usuario=), para compartir o recargar. */
export function UserPicker({ basePath, users, selected, extra = "" }: { basePath: string; users: Option[]; selected: string; extra?: string }) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();

  return (
    <div className="flex items-center gap-3">
      <label htmlFor="user-picker" className="text-sm font-medium">
        Suscriptor
      </label>
      <select
        id="user-picker"
        value={selected}
        onChange={(event) =>
          startTransition(() => router.push(`${basePath}?usuario=${event.target.value}${extra}`))
        }
        className="h-10 min-w-0 flex-1 border border-input bg-card px-3 text-sm sm:max-w-sm"
      >
        {users.map((user) => (
          <option key={user.id} value={user.id}>
            {user.label}
          </option>
        ))}
      </select>
      {pending && <Loader2 aria-label="Cargando" className="size-4 animate-spin text-muted-foreground" />}
    </div>
  );
}
