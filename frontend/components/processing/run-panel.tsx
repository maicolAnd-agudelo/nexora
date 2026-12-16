"use client";

import { useState, useTransition } from "react";
import { FlaskConical, Loader2, Send } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { runProcessingAction } from "@/lib/actions/processing";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";
import { formatEdition } from "@/lib/format";
import { StepList } from "@/components/processing/step-list";
import { RunStatusBadge, describeRun } from "@/components/processing/run-summary";
import { CardError } from "@/components/panel/section-card";

type ProcessingRun = components["schemas"]["ProcessingRun"];

type RunPanelProps = {
  currentEdition: string;
  closedEdition: string;
  timeZone: string;
};

/** Ensayo o procesamiento real de una edición, con su resultado. */
export function RunPanel({ currentEdition, closedEdition, timeZone }: RunPanelProps) {
  const [edition, setEdition] = useState(closedEdition);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [running, setRunning] = useState<"dry" | "real" | null>(null);
  const [result, setResult] = useState<ActionResult<ProcessingRun> | null>(null);
  const [, startTransition] = useTransition();

  const isCurrent = edition >= currentEdition;
  const validDate = /^\d{4}-\d{2}-\d{2}$/.test(edition);
  const busy = running !== null;

  function run(dryRun: boolean) {
    setConfirmOpen(false);
    setRunning(dryRun ? "dry" : "real");
    setResult(null);
    startTransition(async () => {
      const response = await runProcessingAction(edition, dryRun);
      setResult(response);
      setRunning(null);
    });
  }

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap items-end gap-4">
        <div className="flex flex-col gap-2">
          <Label htmlFor="edition">Edición</Label>
          <Input
            id="edition"
            type="date"
            value={edition}
            max={currentEdition}
            onChange={(event) => setEdition(event.target.value)}
            disabled={busy}
            className="h-10 w-48"
          />
        </div>

        <div className="flex flex-wrap gap-2.5">
          <Button
            type="button"
            variant="outline"
            className="h-10"
            disabled={busy || !validDate}
            onClick={() => run(true)}
          >
            {running === "dry" ? <Loader2 className="animate-spin" /> : <FlaskConical />}
            {running === "dry" ? "Ejecutando ensayo…" : "Ejecutar ensayo"}
          </Button>
          <Button
            type="button"
            className="h-10"
            disabled={busy || !validDate || isCurrent}
            onClick={() => setConfirmOpen(true)}
          >
            {running === "real" ? <Loader2 className="animate-spin" /> : <Send />}
            {running === "real" ? "Procesando…" : "Procesar y enviar"}
          </Button>
        </div>
      </div>

      <p className="text-sm text-muted-foreground">
        {isCurrent
          ? "La edición en curso se procesa sola a las 19:00. Puedes hacer un ensayo: recolecta y calcula, pero no envía ni borra nada."
          : "El ensayo recolecta, calcula y cuenta los correos sin enviarlos. Procesar y enviar manda los correos y limpia los datos de esa edición."}
      </p>

      {busy && (
        <p role="status" className="rounded-md bg-accent px-3 py-2.5 text-sm text-accent-foreground">
          Procesando la edición del {formatEdition(edition, false)}. Con el modo IA puede tardar
          varios minutos; no cierres esta página.
        </p>
      )}

      {result && !result.ok && <CardError message={result.error} />}

      {result?.ok && (
        <div className="flex flex-col gap-3 rounded-lg border border-border p-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-semibold">Resultado</p>
              <p className="text-sm text-muted-foreground">{describeRun(result.data, timeZone)}</p>
            </div>
            <RunStatusBadge run={result.data} />
          </div>
          <StepList steps={result.data.steps ?? []} />
          {result.data.error && <CardError message={result.data.error} />}
        </div>
      )}

      <Dialog open={confirmOpen} onOpenChange={setConfirmOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>¿Procesar y enviar la edición?</DialogTitle>
            <DialogDescription>
              Edición del <strong className="text-foreground">{validDate ? formatEdition(edition) : edition}</strong>.
            </DialogDescription>
          </DialogHeader>
          <ul className="flex list-disc flex-col gap-1.5 pl-5 text-sm">
            <li>Se enviarán los correos a los suscriptores que aún no los hayan recibido.</li>
            <li>Al terminar se limpian los titulares y coincidencias de esa edición.</li>
            <li>No se puede deshacer.</li>
          </ul>
          <DialogFooter>
            <DialogClose asChild>
              <Button type="button" variant="outline" className="h-10">
                Cancelar
              </Button>
            </DialogClose>
            <Button type="button" className="h-10" onClick={() => run(false)}>
              <Send />
              Procesar y enviar
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
