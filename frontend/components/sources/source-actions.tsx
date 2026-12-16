"use client";

import { useState, useTransition } from "react";
import { Pause, Play, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { FormMessage } from "@/components/users/form-message";
import { deleteSourceAction, toggleSourceAction } from "@/lib/actions/sources";

/** Pausar, activar y eliminar un medio. */
export function SourceActions({ source }: { source: { id: string; name: string; enabled: boolean } }) {
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [message, setMessage] = useState<{ error?: string; success?: string }>({});
  const [pending, startTransition] = useTransition();

  function toggle() {
    setMessage({});
    startTransition(async () => {
      const result = await toggleSourceAction(source.id, !source.enabled);
      setMessage(
        result.ok
          ? { success: source.enabled ? "Medio pausado: el worker no recolectará sus feeds." : "Medio activado." }
          : { error: result.error },
      );
    });
  }

  function remove() {
    startTransition(async () => {
      const result = await deleteSourceAction(source.id);
      if (result && !result.ok) setMessage({ error: result.error });
    });
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap gap-2.5">
        <Button variant="outline" className="h-10" disabled={pending} onClick={toggle}>
          {source.enabled ? <Pause /> : <Play />}
          {source.enabled ? "Pausar el medio" : "Activar el medio"}
        </Button>
        <Button variant="outline" className="h-10 text-destructive hover:text-destructive" disabled={pending} onClick={() => setConfirmDelete(true)}>
          <Trash2 /> Eliminar
        </Button>
      </div>
      {!confirmDelete && <FormMessage error={message.error} success={message.success} />}
      <ConfirmDialog
        open={confirmDelete}
        onOpenChange={setConfirmDelete}
        title={`¿Eliminar ${source.name}?`}
        description="Se borran el medio y sus feeds. No se puede deshacer."
        confirmLabel="Eliminar"
        destructive
        pending={pending}
        error={confirmDelete ? message.error : null}
        onConfirm={remove}
      />
    </div>
  );
}
