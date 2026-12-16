"use client";

import { useState, useTransition } from "react";
import { Loader2 } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { StatusBadge } from "@/components/status-badge";
import { CardError } from "@/components/panel/section-card";
import { listDeliveriesAction } from "@/lib/actions/mail";
import type { ActionResult } from "@/lib/actions/result";
import type { components } from "@/lib/api/schema";
import { formatDateTime } from "@/lib/format";
import { DELIVERY_STATUS } from "@/lib/mail-labels";

type Delivery = components["schemas"]["Delivery"];

type Props = {
  initialEdition: string;
  initial: ActionResult<Delivery[]>;
  maxEdition: string;
  names: Record<string, string>;
};

/** Registro de envíos de una edición: uno por usuario, con su estado y detalle. */
export function DeliveryLog({ initialEdition, initial, maxEdition, names }: Props) {
  const [edition, setEdition] = useState(initialEdition);
  const [result, setResult] = useState(initial);
  const [pending, startTransition] = useTransition();

  function load(value: string) {
    setEdition(value);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return;
    startTransition(async () => setResult(await listDeliveriesAction(value)));
  }

  const deliveries = result.ok ? result.data : [];
  const counts = {
    sent: deliveries.filter((item) => item.status === "sent").length,
    failed: deliveries.filter((item) => item.status === "failed").length,
    skipped: deliveries.filter((item) => item.status === "skipped").length,
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end gap-4">
        <div className="flex flex-col gap-2">
          <Label htmlFor="log-edition">Edición</Label>
          <Input
            id="log-edition"
            type="date"
            value={edition}
            max={maxEdition}
            onChange={(event) => load(event.target.value)}
            className="h-10 w-48"
          />
        </div>
        {pending && <Loader2 aria-label="Cargando" className="mb-2.5 size-5 animate-spin text-muted-foreground" />}
        {result.ok && deliveries.length > 0 && (
          <p className="mb-2 text-sm text-muted-foreground">
            {counts.sent} {counts.sent === 1 ? "enviado" : "enviados"} · {counts.failed}{" "}
            {counts.failed === 1 ? "fallido" : "fallidos"} · {counts.skipped}{" "}
            {counts.skipped === 1 ? "omitido" : "omitidos"}
          </p>
        )}
      </div>

      {!result.ok ? (
        <CardError message={result.error} />
      ) : deliveries.length === 0 ? (
        <p className="text-sm text-muted-foreground">No hay envíos registrados para esta edición.</p>
      ) : (
        <ul className="flex flex-col rounded-lg border border-border">
          {deliveries.map((delivery) => {
            const status = DELIVERY_STATUS[delivery.status];
            const without = delivery.keywords_without_news ?? [];
            return (
              <li key={delivery.id ?? delivery.user_id} className="flex flex-col gap-1.5 border-b border-border px-4 py-3 last:border-b-0">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="min-w-0 flex-1">
                    <span className="block text-sm font-semibold">{names[delivery.user_id] ?? delivery.email}</span>
                    <span className="block text-xs text-muted-foreground">
                      {delivery.email}
                      {delivery.sent_at && ` · ${formatDateTime(delivery.sent_at)}`}
                    </span>
                  </span>
                  <span className="text-sm text-muted-foreground">
                    {delivery.articles ?? 0} {delivery.articles === 1 ? "noticia" : "noticias"}
                  </span>
                  <StatusBadge {...status} />
                </div>
                {without.length > 0 && (
                  <p className="text-xs text-muted-foreground">Sin noticias: {without.join(", ")}.</p>
                )}
                {delivery.detail && (
                  <p className="rounded-md bg-muted px-3 py-2 text-xs">{delivery.detail}</p>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
