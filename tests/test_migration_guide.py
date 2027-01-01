from __future__ import annotations as _annotations

import ast
import importlib
import inspect
import pathlib
import re
from typing import Any, Final

import pytest

from shazamio import Shazam

_GUIDE: Final[pathlib.Path] = pathlib.Path(__file__).parent.parent / "MIGRATION.md"
_SECTION: Final[re.Pattern[str]] = re.compile(
    r"^## (.+?)\n(.*?)(?=^## |\Z)",
    re.DOTALL | re.MULTILINE,
)

_CODE: Final[re.Pattern[str]] = re.compile(
    r"^```python\n(.*?)^```$",
    re.DOTALL | re.MULTILINE,
)

_CLIENT: Final[str] = "shazam"


def _samples() -> list[pytest.ParameterSet]:
    guide = _GUIDE.read_text(encoding="utf-8")
    samples: list[pytest.ParameterSet] = []

    for heading, body in _SECTION.findall(guide):
        blocks = _CODE.findall(body)

        if blocks:
            sample = pytest.param(
                ast.parse("\n".join(blocks)),
                id=re.sub(r"\W+", "-", heading.lower()),
            )

            samples.append(sample)

    return samples


# A module attribute can be a class, a function or a constant, so its type is open.
def _imported(sample: ast.Module) -> dict[str, Any]:
    names: dict[str, Any] = {}

    for node in ast.walk(sample):
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("shazamio"):
            module = importlib.import_module(node.module or "")
            names |= {alias.name: getattr(module, alias.name, None) for alias in node.names}

    return names


def _client_method(node: ast.expr) -> str | None:
    if (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == _CLIENT
    ):
        return node.attr

    return None


def test_every_walk_of_the_guide_has_its_code() -> None:
    assert len(_samples()) == 4


# The guide shows 0.10 code only, with the 0.9 form in comments, so a name it
#  imports, or a call it makes that 0.10 does not accept, is a broken sample.
@pytest.mark.parametrize("sample", _samples())
def test_every_import_in_the_guide_exists(sample: ast.Module) -> None:
    missing = [name for name, value in _imported(sample).items() if value is None]

    assert missing == []


@pytest.mark.parametrize("sample", _samples())
def test_every_call_in_the_guide_fits_its_signature(sample: ast.Module) -> None:
    imported = _imported(sample)

    for node in ast.walk(sample):
        if not isinstance(node, ast.Call):
            continue

        arguments = {keyword.arg: keyword.value for keyword in node.keywords if keyword.arg}

        if isinstance(node.func, ast.Name) and node.func.id in imported:
            inspect.signature(imported[node.func.id]).bind(*node.args, **arguments)
        elif method := _client_method(node.func):
            assert hasattr(Shazam, method), method
            inspect.signature(getattr(Shazam, method)).bind(_CLIENT, *node.args, **arguments)
