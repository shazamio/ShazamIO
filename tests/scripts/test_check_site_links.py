from pathlib import Path
from typing import Final

import pytest

from scripts.check_site_links import broken_links

_SITE_URL: Final[str] = "https://example.github.io/Project/"


def _write(
    path: Path,
    *,
    body: str,
) -> None:
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(f"<html><body>{body}</body></html>", encoding="utf-8")


@pytest.mark.parametrize(
    ("link", "expected"),
    [
        pytest.param("charts/#top", [], id="relative-anchor"),
        pytest.param("charts/#a%20b", [], id="encoded-anchor"),
        pytest.param("/Project/charts/#top", [], id="root-absolute"),
        pytest.param("/Project", [], id="root-without-slash"),
        pytest.param(f"{_SITE_URL}charts/#top", [], id="full-url"),
        pytest.param("http://example.github.io/Project/charts/#top", [], id="full-url-http"),
        pytest.param("https://example.github.io/Project#top-of-home", [], id="full-url-root"),
        pytest.param(
            "https://EXAMPLE.github.io/Project#missing",
            ["index.html: https://EXAMPLE.github.io/Project#missing: no such anchor"],
            id="full-url-host-case-missing-anchor",
        ),
        pytest.param("char%74s/#top", [], id="encoded-path"),
        pytest.param("/Project/char%74s/#top", [], id="encoded-root-absolute"),
        pytest.param("assets/style.css#x", [], id="fragment-on-file"),
        pytest.param("https://pypi.org/project/shazamio/", [], id="external"),
        pytest.param("https://example.github.io:8443/Project/charts/#missing", [], id="other-port"),
        pytest.param("ftp://example.github.io/Project/charts/#missing", [], id="other-scheme"),
        pytest.param(
            "charts/#missing",
            ["index.html: charts/#missing: no such anchor"],
            id="missing-anchor",
        ),
        pytest.param(
            f"{_SITE_URL}charts/#missing",
            [f"index.html: {_SITE_URL}charts/#missing: no such anchor"],
            id="full-url-missing-anchor",
        ),
        pytest.param(
            "http://example.github.io/Project/charts/#missing",
            ["index.html: http://example.github.io/Project/charts/#missing: no such anchor"],
            id="full-url-http-missing-anchor",
        ),
        pytest.param(
            "//example.github.io/Project/charts/#missing",
            ["index.html: //example.github.io/Project/charts/#missing: no such anchor"],
            id="protocol-relative-missing-anchor",
        ),
        pytest.param(
            "https://example.github.io:443/Project/charts/#missing",
            ["index.html: https://example.github.io:443/Project/charts/#missing: no such anchor"],
            id="default-port-missing-anchor",
        ),
        pytest.param(
            "https://example.github.io",
            ["index.html: https://example.github.io: no such page"],
            id="bare-host",
        ),
        pytest.param("tables/", ["index.html: tables/: no such page"], id="missing-page"),
        pytest.param(
            "../outside.py",
            ["index.html: ../outside.py: no such page"],
            id="outside-site",
        ),
    ],
)
def test_broken_links(
    tmp_path: Path,
    link: str,
    expected: list[str],
) -> None:
    site: Path = tmp_path / "site"
    (tmp_path / "outside.py").write_text("", encoding="utf-8")

    _write(site / "index.html", body=f'<h1 id="top-of-home">Home</h1><a href="{link}">link</a>')
    _write(site / "assets" / "style.css", body="")
    _write(site / "charts" / "index.html", body='<h2 id="top">Top</h2><h2 id="a b">A b</h2>')

    assert broken_links(site, site_url=_SITE_URL) == expected


def test_bare_anchor_on_page_outside_index(tmp_path: Path) -> None:
    site: Path = tmp_path / "site"

    _write(site / "index.html", body="<h1>Home</h1>")
    _write(site / "404.html", body='<h1 id="here">Missing</h1><a href="#here">link</a>')

    assert broken_links(site, site_url=_SITE_URL) == []
