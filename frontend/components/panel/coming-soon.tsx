/** Marcador temporal mientras se construye cada pantalla. */
export function ComingSoon({ stage }: { stage: string }) {
  return (
    <section className="rounded-xl border border-border bg-card p-6 text-sm text-muted-foreground">
      Esta pantalla llega en la etapa {stage}.
    </section>
  );
}
