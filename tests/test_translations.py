"""Tests of the English and Swedish texts, and the icons."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

import pytest

from custom_components.srv_atervinning.models import EventKind, Waste

INTEGRATION = Path(__file__).parent.parent / "custom_components" / "srv_atervinning"
LANGUAGES = ["en", "sv"]


def _load(name: str) -> dict[str, Any]:
    return json.loads((INTEGRATION / name).read_text(encoding="utf-8"))


def _flatten(tree: dict[str, Any], prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for key, value in tree.items():
        if isinstance(value, dict):
            flat |= _flatten(value, f"{prefix}{key}.")
        else:
            flat[f"{prefix}{key}"] = value
    return flat


def _source() -> str:
    return "\n".join(
        path.read_text(encoding="utf-8") for path in INTEGRATION.glob("*.py")
    )


def test_swedish_has_every_english_text() -> None:
    """Every text in English is translated, and nothing else."""
    english = _flatten(_load("translations/en.json"))
    swedish = _flatten(_load("translations/sv.json"))
    assert swedish.keys() == english.keys()


def test_swedish_keeps_the_placeholders() -> None:
    """A translation fills in the same values as the English text."""
    english = _flatten(_load("translations/en.json"))
    for key, text in _flatten(_load("translations/sv.json")).items():
        assert set(re.findall(r"{\w+}", text)) == set(
            re.findall(r"{\w+}", english[key])
        ), key


def test_swedish_is_not_english() -> None:
    """The names are really translated, except those that are only placeholders."""
    english = _flatten(_load("translations/en.json"))
    same = [
        key
        for key, text in _flatten(_load("translations/sv.json")).items()
        if text == english[key] and re.sub(r"\{\w+\}", "", text).strip(" ()")
    ]
    assert same == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_sensor_name(language: str) -> None:
    """Every kind of waste has a name, alone and with its container."""
    sensors = _load(f"translations/{language}.json")["entity"]["sensor"]
    for waste in Waste:
        assert waste.value in sensors, waste
        assert f"{waste.value}_container" in sensors, waste
        assert "{container}" in sensors[f"{waste.value}_container"]["name"], waste
    assert "{content}" in sensors["other"]["name"]


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_event_kind(language: str) -> None:
    """Every job besides an emptying has a name in the calendar."""
    options = _load(f"translations/{language}.json")["selector"]["event_kind"][
        "options"
    ]
    expected = {"extra"} | {
        kind.value for kind in EventKind if kind is not EventKind.EMPTYING
    }
    assert set(options) == expected


def test_every_entity_has_an_icon() -> None:
    """Every name has an icon, and every icon a name."""
    names = _load("translations/en.json")["entity"]
    icons = _load("icons.json")["entity"]
    assert {platform: set(keys) for platform, keys in icons.items()} == {
        platform: set(keys) for platform, keys in names.items()
    }
    events = names["event"]["schedule_changes"]["state_attributes"]["event_type"][
        "state"
    ]
    event_icons = icons["event"]["schedule_changes"]["state_attributes"]["event_type"][
        "state"
    ]
    assert set(events) == set(event_icons)


def test_every_error_and_exception_is_translated() -> None:
    """Every key the code uses for an error has a text, and every text is used."""
    source = _source()
    english = _load("translations/en.json")
    used_errors = set(re.findall(r'errors\[[^\]]+\] = "(\w+)"', source))
    assert used_errors == set(english["config"]["error"])
    used_exceptions = set(re.findall(r'translation_key="(\w+)"', source))
    assert set(english["exceptions"]) <= used_exceptions
    assert set(english["issues"]) <= used_exceptions
