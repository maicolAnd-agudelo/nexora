import { AlertCircle, CheckCircle2 } from "lucide-react";

/** Resultado de enviar un formulario: error de la API o confirmación. */
export function FormMessage({ error, success }: { error?: string | null; success?: string | null }) {
  if (error) {
    return (
      <p role="alert" className="flex items-start gap-2 rounded-md bg-danger-soft px-3 py-2.5 text-sm text-destructive">
        <AlertCircle aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
        {error}
      </p>
    );
  }
  if (success) {
    return (
      <p role="status" className="flex items-start gap-2 rounded-md bg-success-soft px-3 py-2.5 text-sm text-success">
        <CheckCircle2 aria-hidden="true" className="mt-0.5 size-4 shrink-0" />
        {success}
      </p>
    );
  }
  return null;
}
