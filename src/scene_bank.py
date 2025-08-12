"""Loading and validating the scene bank JSON file."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .models import SceneBank


def load_scene_bank(path: str | Path) -> SceneBank:
    p = Path(path)
    with p.open('r', encoding='utf-8') as f:
        data: Any = json.load(f)
    bank = SceneBank(**data)
    return bank
