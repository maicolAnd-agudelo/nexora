"""Pruebas de la extracción del texto de una noticia, con HTML de ejemplo."""

import json

import pytest

from nexora.infrastructure.extraction import (
    extract_article,
    extract_by_selector,
    extract_jsonld,
    extractor,
    mentions_title,
    trim_before_title,
)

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


# ------------------------------------------------------------------------ JSON-LD

BODY = " ".join(PARAGRAPHS)


def page_with_jsonld(jsonld: str, body_html: str = "<p>Menú</p>") -> str:
    return (
        f'<html><head><script type="application/ld+json">{jsonld}</script></head>'
        f"<body>{body_html}</body></html>"
    )


def test_jsonld_article_body() -> None:
    html = page_with_jsonld(
        json.dumps({"@context": "https://schema.org", "@type": "NewsArticle", "articleBody": BODY})
    )

    result = extract_article(html)

    assert result is not None
    assert result.method == "jsonld"
    assert result.partial is False
    assert result.text.startswith("Un suboficial")


def test_jsonld_inside_a_list_and_graph_with_type_lists() -> None:
    in_list = json.dumps([{"@type": "ImageObject"}, {"@type": "Article", "articleBody": BODY}])
    in_graph = json.dumps(
        {"@graph": [{"@type": "WebPage"}, {"@type": ["ReportageNewsArticle"], "articleBody": BODY}]}
    )

    assert extract_jsonld(page_with_jsonld(in_list)) is not None
    assert extract_jsonld(page_with_jsonld(in_graph)) is not None


def test_jsonld_ignores_objects_that_are_not_articles() -> None:
    html = page_with_jsonld(json.dumps({"@type": "WebPage", "articleBody": BODY}))

    assert extract_jsonld(html) is None


def test_jsonld_body_with_html_and_entities_is_cleaned() -> None:
    body = f"<p>{PARAGRAPHS[0]}</p><p>{PARAGRAPHS[1]}&nbsp;con&nbsp;apoyo &amp; control</p>"
    html = page_with_jsonld(json.dumps({"@type": "NewsArticle", "articleBody": body}))

    result = extract_jsonld(html)

    assert result is not None
    assert "<p>" not in result.text
    assert "con apoyo & control" in result.text
    assert "\n\n" in result.text  # Cada <p> es un párrafo.


def test_malformed_jsonld_falls_back_to_trafilatura() -> None:
    html = NEWS_HTML.replace(
        "<head>", '<head><script type="application/ld+json">{"@type": "NewsArticle",</script>'
    )

    result = extract_article(html)

    assert result is not None
    assert result.method == "trafilatura"


def test_selector_wins_over_jsonld() -> None:
    jsonld = json.dumps({"@type": "NewsArticle", "articleBody": "Otro texto. " * 40})
    html = NEWS_HTML.replace(
        "<head>", f'<head><script type="application/ld+json">{jsonld}</script>'
    )

    result = extract_article(html, EL_TIEMPO_SELECTOR)

    assert result is not None
    assert result.method == "selector"


def test_paywalled_jsonld_is_partial_when_it_is_the_longest() -> None:
    jsonld = json.dumps({"@type": "NewsArticle", "isAccessibleForFree": False, "articleBody": BODY})
    html = page_with_jsonld(jsonld, "<p>Contenido exclusivo para suscriptores.</p>")

    result = extract_article(html)

    assert result is not None
    assert result.method == "jsonld"
    assert result.partial is True


def test_paywalled_jsonld_loses_to_a_longer_page_text() -> None:
    teaser = PARAGRAPHS[0]
    jsonld = json.dumps(
        {"@type": "NewsArticle", "isAccessibleForFree": "False", "articleBody": teaser}
    )
    html = NEWS_HTML.replace(
        "<head>", f'<head><script type="application/ld+json">{jsonld}</script>'
    )

    result = extract_article(html)

    assert result is not None
    assert result.method == "trafilatura"
    assert result.partial is True
    assert "La gravedad" in result.text


# ------------------------------------------------------------- recorte por título

TITLE = "Seis militares heridos en ataque en el sur del Cauca"


def test_trim_removes_what_comes_before_the_title() -> None:
    text = "\n\n".join(
        ["Usamos cookies propias y de terceros.", "¿Qué está pasando en Colombia?", TITLE]
        + PARAGRAPHS
    )

    trimmed = trim_before_title(text, "SEIS militares heridos en ataque en el sur del Cáuca.")

    assert trimmed.startswith("Un suboficial")
    assert "cookies" not in trimmed


def test_trim_keeps_text_when_the_title_is_missing_or_late() -> None:
    text = "\n\n".join(PARAGRAPHS)
    late = "\n\n".join([*PARAGRAPHS, TITLE, "Fin."])

    assert trim_before_title(text, TITLE) == text
    assert trim_before_title(late, TITLE) == late
    assert trim_before_title(text, "Corto") == text
    assert trim_before_title(text, None) == text


def test_trafilatura_text_is_trimmed_with_the_page_title(monkeypatch: pytest.MonkeyPatch) -> None:
    # En páginas reales trafilatura a veces incluye avisos y chats antes del título.
    noisy = "\n".join(["Usamos cookies propias y de terceros.", "Hazme un resumen.", TITLE])
    noisy += "\n" + "\n".join(PARAGRAPHS)
    monkeypatch.setattr(extractor.trafilatura, "extract", lambda *args, **kwargs: noisy)
    html = f'<html><head><meta property="og:title" content="{TITLE}"></head><body></body></html>'

    result = extract_article(html)

    assert result is not None
    assert result.method == "trafilatura"
    assert result.text.startswith("Un suboficial")
    assert "Hazme un resumen" not in result.text


def test_the_rss_title_is_preferred_over_the_page_title(monkeypatch: pytest.MonkeyPatch) -> None:
    noisy = "\n".join(["Menú del sitio", TITLE, *PARAGRAPHS])
    monkeypatch.setattr(extractor.trafilatura, "extract", lambda *args, **kwargs: noisy)
    html = '<html><head><meta property="og:title" content="Otro título distinto"></head></html>'

    result = extract_article(html, title=TITLE)

    assert result is not None
    assert result.text.startswith("Un suboficial")


def test_invalid_selector_is_ignored() -> None:
    result = extract_article(NEWS_HTML, "div[[[")

    assert result is not None
    assert result.method == "trafilatura"


# --------------------------------------------------------------- pertinencia

UNRELATED = [
    "La Alcaldía rechazó el hecho de violencia y pidió proteger a las comunidades del barrio.",
    "En el operativo fueron incautadas cuatro pistolas y cientos de proveedores de munición.",
    "El incendio provocó la pérdida de cerca de media hectárea de cobertura vegetal.",
]


def test_mentions_title_needs_half_of_the_title_words() -> None:
    title = "Bucaramanga dio duro golpe a Santa Fe en final de Liga"

    assert mentions_title("Santa Fe perdió la final y Bucaramanga dio el golpe.", title)
    assert not mentions_title("Análisis de la final de la Liga. " + " ".join(UNRELATED), title)


def test_mentions_title_cannot_judge_without_a_useful_title() -> None:
    assert mentions_title("Cualquier texto.", None)
    assert mentions_title("Cualquier texto.", "Gol de Díaz")  # Una sola palabra significativa.


def test_unrelated_trafilatura_text_is_discarded(monkeypatch: pytest.MonkeyPatch) -> None:
    # Página de video: trafilatura toma un bloque de avances de otras noticias.
    monkeypatch.setattr(
        extractor.trafilatura, "extract", lambda *args, **kwargs: "\n".join(UNRELATED * 3)
    )
    html = "<html><body><p>Video del partido.</p></body></html>"

    result = extract_article(html, title="Bucaramanga dio duro golpe a Santa Fe en final de Liga")

    assert result is None  # Quien llama usa la descripción del RSS.
