/**
 * El correo dentro de un iframe aislado: sin scripts ni acceso a la página, y los
 * enlaces se abren en otra pestaña (<base target="_blank">).
 */
export function EmailFrame({ html, title }: { html: string; title: string }) {
  const withBase = html.includes("<head")
    ? html.replace(/<head([^>]*)>/i, '<head$1><base target="_blank">')
    : `<base target="_blank">${html}`;

  return (
    <iframe
      title={title}
      srcDoc={withBase}
      sandbox="allow-popups allow-popups-to-escape-sandbox"
      className="h-[80vh] min-h-[32rem] w-full border border-ink bg-white"
    />
  );
}
