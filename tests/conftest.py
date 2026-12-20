"""Shared pytest fixtures for domain model tests."""

import json
from pathlib import Path
from typing import Any

import pytest

from football_turtle_soup import Puzzle


@pytest.fixture
def football_puzzle() -> Puzzle:
    """Return a realistic 2011 UEFA Champions League final puzzle fixture."""
    fixture_path = Path(__file__).parent / "fixtures" / "football_puzzle.json"
    puzzle_data: Any = json.loads(fixture_path.read_text(encoding="utf-8"))
    return Puzzle.model_validate(puzzle_data)