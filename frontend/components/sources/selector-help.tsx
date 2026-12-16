/** Explicación del article_selector, compartida por crear y editar. */
export function SelectorHelp({ id }: { id: string }) {
  return (
    <p id={id} className="text-sm text-muted-foreground">
      Selector CSS de los párrafos de la noticia, por ejemplo <code className="rounded bg-muted px-1 py-0.5 text-xs">.article-body p</code>.
      Solo lo usa el modo IA para leer la noticia completa. Si lo dejas vacío, Nexora prueba JSON-LD y
      la extracción automática. Pruébalo abajo antes de guardarlo.
    </p>
  );
}
