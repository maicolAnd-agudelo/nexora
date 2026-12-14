"""Extracción del texto principal de una noticia a partir de su HTML.

Se prueban cuatro niveles, en orden, y se usa el primero que dé texto suficiente:

1. El selector CSS configurado en el medio (exacto).
2. El ``articleBody`` del JSON-LD que muchos medios publican para los buscadores.
3. trafilatura (genérico, por heurísticas), recortando lo que aparece antes del título y
   descartando el resultado si no habla de la noticia (por ejemplo, un bloque de avances
   de otras noticias en una página de video).
4. Si nada funciona, devuelve None y quien llama usa la descripción del RSS.
"""

import html as html_lib
import json
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Literal

import lxml.html
import trafilatura
from cssselect import SelectorError
from lxml.etree import ParserError, XPathError

# Sube cada vez que cambie la forma de extraer: el texto guardado con otra versión se
# vuelve a descargar. 1: selector y trafilatura. 2: JSON-LD, recorte por título y
# control de pertinencia.
EXTRACTOR_VERSION = 2

# Menos texto que esto se considera una extracción fallida (por ejemplo, un muro de pago).
MIN_TEXT_CHARS = 200

# Títulos más cortos que esto se confunden con frases del cuerpo: no se usan para recortar.
MIN_TITLE_CHARS = 15

# Parte mínima de las palabras significativas del título que debe aparecer en el texto de
# trafilatura para aceptarlo como el cuerpo de la noticia.
MIN_TITLE_COVERAGE = 0.5
MIN_TITLE_WORD_CHARS = 4

type ExtractionMethod = Literal["selector", "jsonld", "trafilatura"]

_BLOCK_END = re.compile(r"(?i)<br\s*/?>|</p\s*>|</div\s*>|</h[1-6]\s*>|</li\s*>")
_QUOTES = str.maketrans("", "", "\"'‘’“”«»")


@dataclass(frozen=True, slots=True)
class ExtractedText:
    text: str
    method: ExtractionMethod
    partial: bool = False  # True si el medio indica que es solo una parte de la noticia.


@dataclass(frozen=True, slots=True)
class JsonLdBody:
    text: str
    free: bool  # False si el medio declara isAccessibleForFree: false.


# ------------------------------------------------------------------- utilidades


def _clean(text: str) -> str:
    """Une espacios repetidos dentro de cada párrafo y quita líneas vacías."""
    lines = (re.sub(r"\s+", " ", line).strip() for line in text.splitlines())
    return "\n\n".join(line for line in lines if line)


def _parse(html: str) -> Any | None:
    try:
        return lxml.html.fromstring(html)
    except (ParserError, ValueError):
        return None


def _fold(text: str) -> str:
    """Forma comparable de un texto: sin tildes, comillas, mayúsculas ni espacios extra."""
    decomposed = unicodedata.normalize("NFKD", text)
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(plain.translate(_QUOTES).casefold().split()).strip(" .:;")


# --------------------------------------------------------------------- selector


def _select(tree: Any, selector: str) -> str | None:
    try:
        elements = tree.cssselect(selector)
    except (SelectorError, XPathError):
        return None  # Selector mal escrito: se pasa al siguiente nivel.
    # Cada elemento es un párrafo: sus saltos de línea internos son solo formato del HTML.
    paragraphs = (" ".join(element.text_content().split()) for element in elements)
    text = "\n\n".join(paragraph for paragraph in paragraphs if paragraph)
    return text or None


def extract_by_selector(html: str, selector: str) -> str | None:
    """Texto de los elementos que coinciden con el selector, en orden del documento."""
    tree = _parse(html)
    return _select(tree, selector) if tree is not None else None


# ---------------------------------------------------------------------- JSON-LD


def _json_objects(data: Any) -> Iterator[dict[str, Any]]:
    """Objetos de un bloque JSON-LD: sueltos, en una lista o dentro de @graph."""
    if isinstance(data, list):
        for item in data:
            yield from _json_objects(item)
    elif isinstance(data, dict):
        yield data
        if "@graph" in data:
            yield from _json_objects(data["@graph"])


def _is_article(obj: dict[str, Any]) -> bool:
    types = obj.get("@type")
    names = [types] if isinstance(types, str) else types if isinstance(types, list) else []
    return any(isinstance(name, str) and name.endswith("Article") for name in names)


def _is_free(value: Any) -> bool:
    """Solo un False explícito (o el texto "false") indica contenido de pago."""
    if isinstance(value, str):
        return value.strip().casefold() != "false"
    return value is not False


def _body_text(body: str) -> str:
    """articleBody como texto plano: algunos medios lo publican con HTML o entidades."""
    if "<" in body and ">" in body:
        marked = _BLOCK_END.sub("\n", body)
        try:
            fragment = lxml.html.fragment_fromstring(marked, create_parent="div")
            return _clean(fragment.text_content())
        except (ParserError, ValueError):
            pass
    return _clean(html_lib.unescape(body))


def _jsonld(tree: Any) -> JsonLdBody | None:
    for script in tree.xpath('//script[@type="application/ld+json"]'):
        raw = (script.text or "").strip()
        if not raw:
            continue
        try:
            data = json.loads(raw, strict=False)
        except ValueError:
            continue  # JSON-LD mal formado: se ignora.
        for obj in _json_objects(data):
            body = obj.get("articleBody")
            if _is_article(obj) and isinstance(body, str) and body.strip():
                return JsonLdBody(
                    text=_body_text(body), free=_is_free(obj.get("isAccessibleForFree"))
                )
    return None


def extract_jsonld(html: str) -> JsonLdBody | None:
    """El articleBody del primer objeto de tipo *Article del JSON-LD de la página."""
    tree = _parse(html)
    return _jsonld(tree) if tree is not None else None


# ------------------------------------------------------------------- trafilatura


def trim_before_title(text: str, title: str | None) -> str:
    """Quita lo que aparece antes del título (avisos de cookies, menús, chats).

    Solo si el título es un párrafo propio dentro de la primera mitad del texto: si no
    se encuentra, el texto se devuelve igual.
    """
    if not title:
        return text
    target = _fold(title)
    if len(target) < MIN_TITLE_CHARS:
        return text

    paragraphs = text.split("\n\n")
    position = 0
    for index, paragraph in enumerate(paragraphs):
        if position > len(text) / 2:
            break
        if _fold(paragraph) == target:
            rest = "\n\n".join(paragraphs[index + 1 :])
            return rest or text
        position += len(paragraph) + 2
    return text


def _page_title(tree: Any) -> str | None:
    """Título de la noticia según la propia página: og:title o el primer h1."""
    for value in tree.xpath('//meta[@property="og:title"]/@content'):
        if value.strip():
            return str(value).strip()
    for heading in tree.xpath("//h1"):
        text = " ".join(heading.text_content().split())
        if text:
            return text
    return None


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w+", _fold(text)))


def mentions_title(text: str, title: str | None) -> bool:
    """Si el texto habla de la noticia: contiene al menos la mitad de las palabras
    significativas del título (de 4 letras o más, sin tildes ni mayúsculas).

    Sin título, o con menos de dos palabras significativas, no se puede juzgar: True.
    """
    if not title:
        return True
    keywords = {word for word in _words(title) if len(word) >= MIN_TITLE_WORD_CHARS}
    if len(keywords) < 2:
        return True
    found = keywords & _words(text)
    return len(found) / len(keywords) >= MIN_TITLE_COVERAGE


def extract_generic(html: str, title: str | None = None) -> str | None:
    """Texto de trafilatura sin lo previo al título; None si no habla de la noticia."""
    text = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=False,
        favor_precision=True,
    )
    if not text:
        return None
    trimmed = trim_before_title(_clean(text), title)
    return trimmed if mentions_title(trimmed, title) else None


# ------------------------------------------------------------------------ todo


def extract_article(
    html: str,
    selector: str | None = None,
    title: str | None = None,
    min_chars: int = MIN_TEXT_CHARS,
) -> ExtractedText | None:
    """El texto principal de la noticia, o None si no se encontró suficiente texto."""
    tree = _parse(html)
    if tree is None:
        return None
    title = title or _page_title(tree)

    if selector:
        text = _select(tree, selector)
        if text and len(text) >= min_chars:
            return ExtractedText(text=text, method="selector")

    body = _jsonld(tree)
    if body and len(body.text) >= min_chars:
        if body.free:
            return ExtractedText(text=body.text, method="jsonld")
        # El medio declara contenido de pago: el JSON-LD suele traer solo el inicio.
        # Se compara con trafilatura y se usa el más largo; ambos quedan como parciales.
        generic = extract_generic(html, title)
        if generic and len(generic) > len(body.text):
            return ExtractedText(text=generic, method="trafilatura", partial=True)
        return ExtractedText(text=body.text, method="jsonld", partial=True)

    text = extract_generic(html, title)
    if text and len(text) >= min_chars:
        return ExtractedText(text=text, method="trafilatura")
    return None
