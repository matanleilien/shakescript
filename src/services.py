"""Higher-level services orchestrating scheduling and generation."""
from __future__ import annotations
import json
import random
from pathlib import Path
from .models import NetworkScenario, Script
from .scene_bank import load_scene_bank
from .scheduler import schedule_script
from .generation import generate_transmissions_for_scene


def load_scenario(path: str | Path) -> NetworkScenario:
    p = Path(path)
    with p.open('r', encoding='utf-8') as f:
        data = json.load(f)
    return NetworkScenario(**data)


def generate_script(
    scenario_path: str | Path,
    scene_bank_path: str | Path,
    num_days: int,
    min_scenes_per_day: int,
    max_scenes_per_day: int,
    seed: int = 1337,
) -> Script:
    rng = random.Random(seed)
    scenario = load_scenario(scenario_path)
    bank = load_scene_bank(scene_bank_path)
    script = schedule_script(
        scenario,
        bank,
        num_days=num_days,
        min_scenes_per_day=min_scenes_per_day,
        max_scenes_per_day=max_scenes_per_day,
        rng=rng,
    )
    # generate transmissions
    for day in script.days:
        for scene in day.scenes:
            scene.transmissions = generate_transmissions_for_scene(scene, scenario, rng)
    # assign global transmission indices
    g_tr = 1
    for day in script.days:
        for scene in day.scenes:
            for tr in scene.transmissions:
                tr.global_index = g_tr
                g_tr += 1
    return script
