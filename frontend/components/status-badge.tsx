import { Badge } from "@/components/ui/badge";
import type { Tone } from "@/lib/processing-labels";
import { cn } from "@/lib/utils";

const TONE_CLASSES: Record<Tone, string> = {
  success: "bg-success-soft text-success",
  warning: "bg-warning-soft text-warning",
  danger: "bg-danger-soft text-destructive",
  info: "bg-accent text-accent-foreground",
  neutral: "bg-muted text-muted-foreground",
};

/** Etiqueta redonda de estado (correcto, con errores, falló…). */
export function StatusBadge({
  label,
  tone,
  className,
}: {
  label: string;
  tone: Tone;
  className?: string;
}) {
  return (
    <Badge
      variant="outline"
      className={cn(
        "rounded-full border-transparent px-2.5 py-1 font-semibold",
        TONE_CLASSES[tone],
        className,
      )}
    >
      {label}
    </Badge>
  );
}
