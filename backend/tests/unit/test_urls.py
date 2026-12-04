"""Pruebas de normalización de URLs."""

from nexora.modules.scraping.urls import normalize_url


def test_removes_tracking_parameters() -> None:
    url = "https://medio.test/nota?utm_source=rss&utm_medium=feed&id=5&fbclid=abc"
    assert normalize_url(url) == "https://medio.test/nota?id=5"


def test_removes_fragment() -> None:
    assert normalize_url("https://medio.test/nota#comentarios") == "https://medio.test/nota"


def test_lowercases_scheme_and_host_but_not_path() -> None:
    assert normalize_url("HTTPS://Medio.TEST/Deportes/Nota") == "https://medio.test/Deportes/Nota"


def test_strips_whitespace() -> None:
    assert normalize_url("  https://medio.test/nota  ") == "https://medio.test/nota"


def test_equivalent_urls_are_equal() -> None:
    assert normalize_url("https://medio.test/nota?utm_campaign=x#top") == normalize_url(
        "https://MEDIO.test/nota"
    )
