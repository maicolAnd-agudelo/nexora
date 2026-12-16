import { LogOut } from "lucide-react";
import { logout } from "@/lib/auth/actions";
import { getCurrentUser } from "@/lib/auth/current-user";

/** Nombre del administrador y botón para cerrar sesión, al pie del menú. */
export async function UserMenu() {
  const user = await getCurrentUser();

  return (
    <div className="flex items-center gap-3 rounded-lg px-2 py-2">
      <span
        aria-hidden="true"
        className="flex size-9 shrink-0 items-center justify-center rounded-full bg-muted text-sm font-semibold text-foreground"
      >
        {user.name.trim().charAt(0).toUpperCase()}
      </span>
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-semibold">{user.name}</p>
        <p className="truncate text-xs text-muted-foreground">{user.email}</p>
      </div>
      <form action={logout}>
        <button
          type="submit"
          aria-label="Cerrar sesión"
          title="Cerrar sesión"
          className="flex size-10 items-center justify-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground"
        >
          <LogOut aria-hidden="true" className="size-4" />
        </button>
      </form>
    </div>
  );
}

/** Lo que se ve mientras llega el usuario desde la API. */
export function UserMenuSkeleton() {
  return (
    <div className="flex items-center gap-3 px-2 py-2" aria-hidden="true">
      <span className="size-9 rounded-full bg-muted" />
      <div className="flex flex-1 flex-col gap-1.5">
        <span className="h-3 w-24 rounded bg-muted" />
        <span className="h-2.5 w-32 rounded bg-muted" />
      </div>
    </div>
  );
}
