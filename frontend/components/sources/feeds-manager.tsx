"use client";

import { useState, useTransition } from "react";
import { Check, Loader2, Pause, Pencil, Play, Plus, Trash2, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/confirm-dialog";
import { StatusBadge } from "@/components/status-badge";
import { FormMessage } from "@/components/users/form-message";
import { FeedFields } from "@/components/sources/feed-fields";
import {
  addFeedAction,
  deleteFeedAction,
  toggleFeedAction,
  updateFeedAction,
} from "@/lib/actions/sources";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";
import { feedSchema } from "@/lib/validation/sources";

type Feed = components["schemas"]["Feed"];
type Draft = { url: string; section: string };
type DraftErrors = { url?: string; section?: string };

/** Valida un feed en el navegador y devuelve los errores por campo. */
function validate(draft: Draft): DraftErrors | null {
  const parsed = feedSchema.safeParse(draft);
  if (parsed.success) return null;
  const errors: DraftErrors = {};
  for (const issue of parsed.error.issues) {
    const field = issue.path[0] as keyof DraftErrors;
    errors[field] ??= issue.message;
  }
  return errors;
}

/** Tabla de feeds de un medio: editar, pausar, activar, eliminar y agregar. */
export function FeedsManager({ sourceId, feeds }: { sourceId: string; feeds: Feed[] }) {
  const [editing, setEditing] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState<Draft>({ url: "", section: "" });
  const [editErrors, setEditErrors] = useState<DraftErrors>({});
  const [newDraft, setNewDraft] = useState<Draft>({ url: "", section: "" });
  const [newErrors, setNewErrors] = useState<DraftErrors>({});
  const [toDelete, setToDelete] = useState<Feed | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<{ error?: string; success?: string }>({});
  const [, startTransition] = useTransition();

  function run(key: string, task: () => Promise<ActionResult>, success: string, after?: () => void) {
    setBusy(key);
    setMessage({});
    startTransition(async () => {
      const result = await task();
      setBusy(null);
      if (result.ok) {
        after?.();
        setMessage({ success });
      } else {
        setMessage({ error: result.error });
      }
    });
  }

  function startEdit(feed: Feed) {
    setEditing(feed.id ?? null);
    setEditDraft({ url: feed.url, section: feed.section ?? "" });
    setEditErrors({});
  }

  function saveEdit(feedId: string) {
    const errors = validate(editDraft);
    if (errors) return setEditErrors(errors);
    run(`edit-${feedId}`, () => updateFeedAction(sourceId, feedId, editDraft), "Feed guardado.", () =>
      setEditing(null),
    );
  }

  function add() {
    const errors = validate(newDraft);
    if (errors) return setNewErrors(errors);
    setNewErrors({});
    run("add", () => addFeedAction(sourceId, newDraft), "Feed agregado.", () =>
      setNewDraft({ url: "", section: "" }),
    );
  }

  const active = feeds.filter((feed) => feed.enabled !== false).length;

  return (
    <div className="flex flex-col gap-4">
      <p className="text-sm text-muted-foreground">
        {active} de {feeds.length} {feeds.length === 1 ? "feed activo" : "feeds activos"}. La sección se
        envía en el prompt del modo IA y ayuda a la regla de sección.
      </p>

      {feeds.length > 0 && (
        <ul className="flex flex-col rounded-lg border border-border">
          {feeds.map((feed) => {
            const id = feed.id ?? feed.url;
            const enabled = feed.enabled !== false;
            if (editing === id) {
              return (
                <li key={id} className="flex flex-wrap items-start gap-2 border-b border-border p-3 last:border-b-0">
                  <FeedFields
                    idPrefix={`edit-${id}`}
                    url={editDraft.url}
                    section={editDraft.section}
                    onChange={setEditDraft}
                    errors={editErrors}
                    disabled={busy !== null}
                  />
                  <div className="flex gap-1.5">
                    <Button className="h-10" disabled={busy !== null} onClick={() => saveEdit(id)}>
                      {busy === `edit-${id}` ? <Loader2 className="animate-spin" /> : <Check />} Guardar
                    </Button>
                    <Button variant="ghost" size="icon" className="size-10" disabled={busy !== null} onClick={() => setEditing(null)} aria-label="Cancelar">
                      <X />
                    </Button>
                  </div>
                </li>
              );
            }
            return (
              <li key={id} className="flex flex-wrap items-center gap-3 border-b border-border px-4 py-3 last:border-b-0">
                <div className="min-w-0 flex-1">
                  <p className="break-all text-sm">{feed.url}</p>
                  <p className="text-xs text-muted-foreground">{feed.section ?? "Sin sección"}</p>
                </div>
                <StatusBadge label={enabled ? "Activo" : "Pausado"} tone={enabled ? "success" : "neutral"} />
                <div className="flex gap-1">
                  <Button variant="ghost" size="icon" className="size-10" disabled={busy !== null} onClick={() => startEdit(feed)} aria-label={`Editar ${feed.url}`}>
                    <Pencil />
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="size-10"
                    disabled={busy !== null}
                    onClick={() =>
                      run(`toggle-${id}`, () => toggleFeedAction(sourceId, id, !enabled), enabled ? "Feed pausado." : "Feed activado.")
                    }
                    aria-label={enabled ? `Pausar ${feed.url}` : `Activar ${feed.url}`}
                    title={enabled ? "Pausar" : "Activar"}
                  >
                    {busy === `toggle-${id}` ? <Loader2 className="animate-spin" /> : enabled ? <Pause /> : <Play />}
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="size-10 text-destructive hover:text-destructive"
                    disabled={busy !== null}
                    onClick={() => setToDelete(feed)}
                    aria-label={`Eliminar ${feed.url}`}
                  >
                    <Trash2 />
                  </Button>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <div className="flex flex-col gap-2 rounded-lg bg-muted/60 p-3">
        <p className="text-sm font-medium">Agregar un feed</p>
        <div className="flex flex-wrap items-start gap-2">
          <FeedFields idPrefix="new-feed" url={newDraft.url} section={newDraft.section} onChange={setNewDraft} errors={newErrors} disabled={busy !== null} />
          <Button className="h-10" disabled={busy !== null} onClick={add}>
            {busy === "add" ? <Loader2 className="animate-spin" /> : <Plus />} Agregar
          </Button>
        </div>
      </div>

      <FormMessage error={message.error} success={message.success} />

      <ConfirmDialog
        open={toDelete !== null}
        onOpenChange={(open) => !open && setToDelete(null)}
        title="¿Eliminar este feed?"
        description={<span className="break-all">{toDelete?.url}</span>}
        confirmLabel="Eliminar"
        destructive
        pending={busy === "delete"}
        onConfirm={() => {
          const id = toDelete?.id;
          if (!id) return;
          run("delete", () => deleteFeedAction(sourceId, id), "Feed eliminado.", () => setToDelete(null));
        }}
      />
    </div>
  );
}
