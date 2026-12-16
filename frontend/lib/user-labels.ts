import type { components } from "@/lib/api/schema";

type UserRole = components["schemas"]["UserRole"];
type SubscriptionMode = components["schemas"]["SubscriptionMode"];

export const ROLE_LABELS: Record<UserRole, string> = {
  admin: "Administrador",
  subscriber: "Suscriptor",
};

export const ROLE_DESCRIPTIONS: Record<UserRole, string> = {
  admin: "Entra al panel con contraseña. Puede recibir el correo diario o no.",
  subscriber: "Solo recibe el correo diario. No entra al panel.",
};

export const MODE_LABELS: Record<SubscriptionMode, string> = {
  semantic: "Semántico",
  ai: "IA",
};

export const MODE_DESCRIPTIONS: Record<SubscriptionMode, string> = {
  semantic: "Compara el significado con un modelo local. Rápido y sin depender de Ollama.",
  ai: "Ollama califica cada noticia y escribe un resumen por tema. Más preciso, más lento.",
};
