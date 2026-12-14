"""Pruebas de la extracción del texto de una noticia, con HTML de ejemplo."""

from nexora.infrastructure.extraction import extract_article, extract_by_selector

# Párrafos largos: trafilatura necesita texto suficiente para reconocer el cuerpo.
PARAGRAPHS = [
    "Un suboficial y cinco soldados profesionales del Ejército Nacional resultaron heridos "
    "durante un ataque armado registrado en el sur del Cauca, mientras cumplían labores de "
    "seguridad en la vía Panamericana, según informó la Tercera División.",
    "Las víctimas pertenecen al Grupo Liviano de Caballería, unidad adscrita a la Vigésima "
    "Novena Brigada. Al momento de los hechos adelantaban operaciones de control en el "
    "corredor que comunica a los departamentos del Cauca y Nariño.",
    "La gravedad de la situación obligó a coordinar su traslado aéreo hacia Popayán, donde "
    "fueron puestos bajo valoración de personal médico con el apoyo de la aviación del "
    "Ejército, que facilitó el transporte de los heridos.",
]

# Estructura de El Tiempo: aviso de cookies, lead, cuerpo con párrafos y una tarjeta
# de "lea también" dentro del cuerpo que no debe entrar en el texto.
NEWS_HTML = f"""
<html><head><title>Ataque en el Cauca</title></head><body>
<div class="c-popup">En este portal utilizamos cookies propias y de terceros.</div>
<main>
<article class="u-estructura u-estructura--articulo">
  <h1 class="c-articulo__titulo">Seis militares heridos en ataque en el sur del Cauca</h1>
  <div class="c-lead"><h2 class="c-lead__titulo">Los uniformados adelantaban labores de
  seguridad en el corredor de la vía Panamericana.</h2></div>
  <div class="c-cuerpo">
    <div class="paragraph">{PARAGRAPHS[0]}</div>
    <article class="c-articulo--mini"><p class="c-articulo__detalle__txt">Lea también:
    otra noticia relacionada.</p></article>
    <div class="paragraph">{PARAGRAPHS[1]}</div>
    <div class="paragraph">{PARAGRAPHS[2]}</div>
  </div>
</article>
</main>
<footer>Todos los derechos reservados.</footer>
</body></html>
"""

EL_TIEMPO_SELECTOR = ".c-lead__titulo, article.u-estructura--articulo .c-cuerpo .paragraph"


def test_selector_keeps_order_and_skips_related_cards() -> None:
    result = extract_article(NEWS_HTML, EL_TIEMPO_SELECTOR)

    assert result is not None
    assert result.method == "selector"
    assert result.text.startswith("Los uniformados adelantaban labores de seguridad")
    assert result.text.index("Un suboficial") < result.text.index("La gravedad")
    assert "Lea también" not in result.text
    assert "cookies" not in result.text


def test_paragraphs_are_separated_and_spaces_normalized() -> None:
    text = extract_by_selector(NEWS_HTML, EL_TIEMPO_SELECTOR)

    assert text is not None
    assert "\n\n" in text
    assert "labores de seguridad en el corredor" in text  # Salto de línea interno unido.


def test_without_selector_uses_trafilatura() -> None:
    result = extract_article(NEWS_HTML)

    assert result is not None
    assert result.method == "trafilatura"
    assert "Un suboficial y cinco soldados" in result.text


def test_selector_that_matches_nothing_falls_back_to_trafilatura() -> None:
    result = extract_article(NEWS_HTML, ".no-existe")

    assert result is not None
    assert result.method == "trafilatura"


def test_page_without_article_text_returns_none() -> None:
    html = "<html><body><p>Contenido exclusivo para suscriptores.</p></body></html>"

    assert extract_article(html, EL_TIEMPO_SELECTOR) is None


def test_invalid_html_returns_none() -> None:
    assert extract_article("") is None
