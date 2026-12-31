import dataclasses
import pathlib
import re
import types
import typing
from typing import Final

import pytest
from pydantic import BaseModel

from shazamio import Retry, models

_DOCS: Final[pathlib.Path] = pathlib.Path(__file__).parent.parent / "docs"

# A field table follows the text naming its model, e.g. "### `TrackInfo`".
_FIELD_TABLE: Final[re.Pattern[str]] = re.compile(
    r"((?:^(?!\|).*\n)+)^\| Field \|.*\n^\|[-|]+\|\n((?:^\|.*\n)+)",
    re.MULTILINE,
)

_MODEL_NAME: Final[re.Pattern[str]] = re.compile(r"`([A-Z]\w*)`")

_RETRY_TABLE: Final[re.Pattern[str]] = re.compile(
    r"^\| Setting \| Default \|.*\n^\|[-|]+\|\n((?:^\|.*\n)+)",
    re.MULTILINE,
)

_CODE_SPAN: Final[re.Pattern[str]] = re.compile(r"^`([^`]+)`$")

# The status row, e.g. "`429` and every status from `500` up"; statuses end below 1000.
_STATUSES: Final[re.Pattern[str]] = re.compile(r"^`(\d+)` and every status from `(\d+)` up$")

_NULLABLE: Final[str] = "or `None`"
_FILLED: Final[str] = ", never `None`"

# The least payload each model takes; `model_post_init` fills the "never `None`" fields.
_LEAST_PAYLOAD: Final[dict[type[BaseModel], dict[str, str]]] = {
    models.TrackInfo: {"key": "1", "title": "t", "subtitle": "s"},
}


def _cells(row: str) -> list[str]:
    return [cell.strip() for cell in row.strip().strip("|").split("|")]


def _field_tables() -> list[pytest.ParameterSet]:
    tables: list[pytest.ParameterSet] = []

    for page in sorted(_DOCS.glob("*.md")):
        for text, rows in _FIELD_TABLE.findall(page.read_text(encoding="utf-8")):
            name = _MODEL_NAME.findall(text)[-1]

            table = pytest.param(
                getattr(models, name),
                [_cells(row) for row in rows.splitlines()],
                id=f"{page.stem}-{name}",
            )

            tables.append(table)

    return tables


def _allows_none(annotation: type | None) -> bool:
    return isinstance(annotation, types.UnionType) and type(None) in typing.get_args(annotation)


def test_the_pages_hold_the_field_tables() -> None:
    names = {table.id for table in _field_tables()}

    assert names == {
        "charts-ChartTrack",
        "tracks-MatchModel",
        "tracks-ResponseTrack",
        "tracks-TrackInfo",
        "tracks-YoutubeData",
    }


@pytest.mark.parametrize(("model", "rows"), _field_tables())
def test_a_field_table_lists_every_field_and_whether_it_can_be_none(
    model: type[BaseModel],
    rows: list[list[str]],
) -> None:
    documented = {row[0].strip("`"): row[1] for row in rows}

    assert set(documented) == set(model.model_fields)

    for name, field in model.model_fields.items():
        cell = documented[name]

        if cell.endswith(_FILLED):
            least = model.model_validate(_LEAST_PAYLOAD[model])

            assert getattr(least, name) is not None, name
        else:
            assert cell.endswith(_NULLABLE) == _allows_none(field.annotation), name


def test_the_retry_table_gives_every_setting_and_its_default() -> None:
    page = (_DOCS / "client.md").read_text(encoding="utf-8")
    table = _RETRY_TABLE.search(page)

    assert table is not None

    documented = {row[0].strip("`"): row[1] for row in map(_cells, table.group(1).splitlines())}
    defaults = {field.name: field.default for field in dataclasses.fields(Retry)}

    assert set(documented) == set(defaults)

    for name, default in defaults.items():
        literal = _CODE_SPAN.match(documented[name])

        # The status set is too long for a literal, so the row describes it.
        if name == "statuses":
            described = _STATUSES.match(documented[name])

            assert described is not None
            assert {int(described.group(1)), *range(int(described.group(2)), 1000)} == default
        else:
            assert literal is not None, name
            assert literal.group(1) == repr(default), name
