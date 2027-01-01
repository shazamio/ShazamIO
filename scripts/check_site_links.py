"""Fail when a built documentation page links to a page or an anchor that does not exist.

`zensical build --strict` reports neither: it rewrites a link to a missing
`MIGRATION.md` into `../MIGRATION/` and builds on. `just docs-build` runs this
over `site/` after every build.
"""

import sys
import tomllib
from collections.abc import Sequence
from collections.abc import Set as AbstractSet
from html.parser import HTMLParser
from pathlib import Path
from typing import Final
from urllib.parse import unquote, urlsplit

__all__ = [
    "broken_links",
    "main",
]

_SITE: Final[Path] = Path("site")
_CONFIG: Final[Path] = Path("zensical.toml")


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__()

        self._ids: set[str] = set()
        self._links: list[str] = []

    @property
    def ids(self) -> AbstractSet[str]:
        return self._ids

    @property
    def links(self) -> Sequence[str]:
        return self._links

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        for name, value in attrs:
            if name == "id" and value:
                self._ids.add(value)
            elif tag == "a" and name == "href" and value:
                self._links.append(value)


def _parse(page: Path) -> _Page:
    parser = _Page()
    parser.feed(page.read_text(encoding="utf-8"))

    return parser


def _target(
    page: Path,
    *,
    site: Path,
    path: str,
    root: str,
) -> Path:
    if not path:
        return page

    # The 404 page links from the root of the site, as `/ShazamIO/charts/`,
    #  since it is served at whatever URL was missing.
    base = root.rstrip("/")
    if path == base or path.startswith(root):
        target = (site / unquote(path.removeprefix(base).lstrip("/"))).resolve()
    else:
        target = (page.parent / unquote(path)).resolve()
    if path.endswith("/") or target.is_dir():
        return target / "index.html"

    return target


def broken_links(
    site: Path,
    *,
    site_url: str,
) -> list[str]:
    """Return one line per link under `site` to a missing page or anchor."""
    site = site.resolve()
    home = urlsplit(site_url)
    root = home.path
    pages = {page.resolve(): _parse(page) for page in site.rglob("*.html")}
    broken: list[str] = []

    for page, parsed in pages.items():
        for link in parsed.links:
            parts = urlsplit(link)

            # The files the site includes link to it by full URL, since the
            #  same text is read on GitHub and PyPI.
            if (
                parts.netloc
                and parts.scheme in {"", "http", "https"}
                and parts.hostname == home.hostname
                and parts.port in {None, 80, 443}
            ):
                parts = parts._replace(
                    scheme="",
                    netloc="",
                    path=parts.path or "/",
                )

            if parts.scheme or parts.netloc:
                continue

            target = _target(
                page,
                site=site,
                path=parts.path,
                root=root,
            )

            where = f"{page.relative_to(site)}: {link}"

            if not target.is_relative_to(site) or not target.is_file():
                broken.append(f"{where}: no such page")
            elif (
                parts.fragment
                and target in pages
                and unquote(parts.fragment) not in pages[target].ids
            ):
                broken.append(f"{where}: no such anchor")

    return broken


def main() -> int:
    """Print every broken link under `site/`, and return 1 when there is one."""
    with _CONFIG.open("rb") as config:
        site_url = tomllib.load(config)["project"]["site_url"]

    broken = broken_links(
        _SITE,
        site_url=site_url,
    )

    for line in broken:
        print(line, file=sys.stderr)

    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
