"""Pruebas de la interpretación de feeds y la limpieza de HTML."""

from datetime import UTC, datetime

import pytest

from nexora.infrastructure.feeds import FeedFetchError, html_to_text, parse_feed

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Medio de prueba</title>
    <item>
      <title>Millonarios gana &amp; celebra</title>
      <link>https://medio.test/deportes/nota-1</link>
      <description><![CDATA[<p>Resumen <b>corto</b></p><img src="foto.jpg"/>]]></description>
      <pubDate>Fri, 04 Dec 2026 15:20:00 GMT</pubDate>
      <category>Fútbol</category>
    </item>
    <item>
      <title>Noticia sin fecha</title>
      <link>https://medio.test/nota-2</link>
    </item>
  </channel>
</rss>
""".encode()


def test_parses_rss_entry() -> None:
    first, _ = parse_feed(RSS, "application/rss+xml; charset=utf-8")

    assert first.title == "Millonarios gana & celebra"
    assert first.link == "https://medio.test/deportes/nota-1"
    assert first.description == "Resumen corto"
    assert first.published_at == datetime(2026, 12, 4, 15, 20, tzinfo=UTC)
    assert first.categories == ["Fútbol"]


def test_entry_without_date_has_no_published_at() -> None:
    _, second = parse_feed(RSS)
    assert second.published_at is None


def test_empty_feed_returns_no_entries() -> None:
    empty = b'<rss version="2.0"><channel><title>Vacio</title></channel></rss>'
    assert parse_feed(empty) == []


def test_invalid_content_raises() -> None:
    with pytest.raises(FeedFetchError):
        parse_feed(b"esto no es un feed")


def test_html_to_text_separates_blocks() -> None:
    assert html_to_text("<p>Hola</p><p>mundo</p>") == "Hola mundo"


def test_html_to_text_ignores_scripts() -> None:
    assert html_to_text("<script>alert(1)</script>Texto") == "Texto"


def test_html_to_text_returns_none_when_empty() -> None:
    assert html_to_text(None) is None
    assert html_to_text("   <br/> ") is None
