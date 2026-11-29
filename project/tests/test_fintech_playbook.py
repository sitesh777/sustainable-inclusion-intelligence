"""Verify that playbook numbers trace back to their cited generated assets."""
from __future__ import annotations

import json
import re
from pathlib import Path

from scripts.build_fintech_playbook import ROOT, build


NUMBER = re.compile(r"(?<![A-Za-z])\d+(?:\.\d+)?%?")


def _numbers_from_sources(paths: list[str]) -> list[float]:
    values = []
    for relative in paths:
        content = (ROOT / relative).read_text(encoding="utf-8")
        for token in NUMBER.findall(content):
            try:
                values.append(float(token.rstrip("%")))
            except ValueError:
                continue
    return values


def test_generated_playbook_numbers_are_present_in_cited_assets():
    recommendations = build()
    payload = json.loads((ROOT / "reports" / "fintech_playbook.json").read_text(encoding="utf-8"))
    assert payload["label"] == "Evidence-informed playbook — not causal advice"
    assert recommendations == payload["recommendations"]
    assert recommendations

    for recommendation in recommendations:
        assert recommendation["sources"]
        source_values = _numbers_from_sources(recommendation["sources"])
        for token in NUMBER.findall(recommendation["text"]):
            is_percent = token.endswith("%")
            displayed = float(token.rstrip("%"))
            places = len(token.rstrip("%").split(".", maxsplit=1)[1]) if "." in token.rstrip("%") else 0
            found = any(
                round(value * 100 if is_percent else value, places) == round(displayed, places)
                for value in source_values
            )
            assert found, f"{token} in {recommendation['id']} is absent from {recommendation['sources']}"

    markdown = (ROOT / "reports" / "fintech_playbook.md").read_text(encoding="utf-8")
    assert "Evidence-informed playbook, not causal advice." in markdown
