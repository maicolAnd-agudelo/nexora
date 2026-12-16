import type { components } from "@/lib/api/schema";

type DiscardReason = components["schemas"]["DiscardReason"];
type ContentMethod = components["schemas"]["ContentMethod"];

export const DISCARD_LABELS: Record<DiscardReason, string> = {
  no_date: "sin fecha",
  out_of_window: "fuera de la ventana",
  invalid: "inválido",
};

export const METHOD_LABELS: Record<ContentMethod, string> = {
  selector: "Selector del medio",
  jsonld: "JSON-LD (articleBody)",
  trafilatura: "Extracción automática (trafilatura)",
  description: "Descripción del RSS",
};
