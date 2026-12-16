import type { components } from "@/lib/api/schema";
import type { Tone } from "@/lib/processing-labels";

type DeliveryStatus = components["schemas"]["DeliveryStatus"];

export const DELIVERY_STATUS: Record<DeliveryStatus, { label: string; tone: Tone }> = {
  sent: { label: "Enviado", tone: "success" },
  failed: { label: "Falló", tone: "danger" },
  skipped: { label: "Omitido", tone: "neutral" },
};
