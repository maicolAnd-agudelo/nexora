import Link from "next/link";
import { cn } from "@/lib/utils";

/** Logotipo del panel: inicial en un cuadro con el color primario. */
export function Brand({ className }: { className?: string }) {
  return (
    <Link
      href="/"
      className={cn("flex items-center gap-2.5 rounded-md outline-offset-4", className)}
    >
      <span
        aria-hidden="true"
        className="flex size-8 items-center justify-center rounded-lg bg-primary text-[15px] font-bold text-primary-foreground"
      >
        N
      </span>
      <span className="text-lg font-bold tracking-tight">Nexora</span>
    </Link>
  );
}
