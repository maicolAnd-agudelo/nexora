"use client";

import { useState, useTransition } from "react";
import { LogOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { logout } from "@/lib/auth/actions";

/** Cierra todas las sesiones del administrador, también esta. */
export function SessionsPanel() {
  const [open, setOpen] = useState(false);
  const [pending, startTransition] = useTransition();

  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm text-muted-foreground">
        Útil si dejaste el panel abierto en otro equipo. Tus tokens dejan de servir en todos lados y
        tendrás que volver a entrar.
      </p>
      <div>
        <Button variant="outline" className="h-10" onClick={() => setOpen(true)}>
          <LogOut /> Cerrar todas mis sesiones
        </Button>
      </div>
      <ConfirmDialog
        open={open}
        onOpenChange={setOpen}
        title="¿Cerrar todas tus sesiones?"
        description="Se cierran en todos los equipos, incluido este."
        confirmLabel="Cerrar sesiones"
        pending={pending}
        onConfirm={() => startTransition(() => logout())}
      />
    </div>
  );
}
