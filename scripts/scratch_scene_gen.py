"""Scratch script for experimenting with single scene generation.
Run examples:
  python scripts/scratch_scene_gen.py --template flex_supply_arrival --seed 42
  python scripts/scratch_scene_gen.py --template free_incident_sighting --random-seed
  python scripts/scratch_scene_gen.py --template rigid_hourly_check --start-time 09:00:00 --no-csv
"""
from __future__ import annotations
import random
from pathlib import Path
import json
import sys
import csv
import argparse

# Ensure project root (so 'src' package is importable) is on sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.services import load_scenario  # type: ignore
from src.scene_bank import load_scene_bank  # type: ignore
from src.models import Scene  # type: ignore
from src.generation import generate_transmissions_for_scene  # type: ignore

SCENARIO_PATH = BASE_DIR / 'data' / 'scenario_examples' / 'patrol_scenario.json'
SCENE_BANK_PATH = BASE_DIR / 'data' / 'scene_bank.json'


def generate_single_scene(template_id: str, seed: int | None = 1337, start_time: str | None = None, export_csv: bool = True):
    if seed is None:
        rng = random.Random()  # system entropy
    else:
        rng = random.Random(seed)
    scenario = load_scenario(SCENARIO_PATH)
    bank = load_scene_bank(SCENE_BANK_PATH)
    tmpl = next(t for t in bank.templates if t.id == template_id)

    # Decide start time
    if tmpl.type == 'RIGID' and tmpl.constraints.fixed_times:
        # use first fixed time unless overridden
        st = start_time or tmpl.constraints.fixed_times[0]
    else:
        if start_time:
            st = start_time
        else:
            hour = rng.randint(8, 11)
            minute = rng.randint(0, 59)
            st = f"{hour:02d}:{minute:02d}:00"

    scene = Scene(
        global_index=None,
        day_index=1,
        template_id=tmpl.id,
        type=tmpl.type,
        description=tmpl.description,
        start_time=st,
        transmissions=[]
    )

    scene.transmissions = generate_transmissions_for_scene(scene, scenario, rng)
    for i, tr in enumerate(scene.transmissions, start=1):
        tr.global_index = i

    # Print output Hebrew
    print(f"סצינה: {scene.description} | התחלה: {scene.start_time}")
    for tr in scene.transmissions:
        actor = next(a for a in scenario.main_actors if a.id == tr.actor_id)
        print(f"{tr.start_time} {actor.callsign}: {tr.text}")

    if export_csv:
        outputs_dir = BASE_DIR / 'outputs'
        outputs_dir.mkdir(parents=True, exist_ok=True)
        out_path = outputs_dir / f"scene_{tmpl.id}.csv"
        actors_map = {a.id: a.callsign for a in scenario.main_actors}
        with out_path.open('w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                'day_index','scene_global_index','scene_template_id','scene_type','scene_description','scene_start_time',
                'transmission_global_index','transmission_scene_index','transmission_start_time','actor_callsign','text'
            ])
            for tr in scene.transmissions:
                writer.writerow([
                    scene.day_index,
                    scene.global_index or '',
                    scene.template_id,
                    scene.type,
                    scene.description,
                    scene.start_time,
                    tr.global_index,
                    tr.scene_index,
                    tr.start_time,
                    actors_map.get(tr.actor_id, tr.actor_id),
                    tr.text
                ])
        print(f"נשמר קובץ CSV: {out_path}")

    return scene


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate a single scene from a template.')
    parser.add_argument('--template', '-t', default='flex_supply_arrival', help='Template ID to use')
    parser.add_argument('--seed', type=int, default=None, help='Deterministic seed (omit for random)')
    parser.add_argument('--random-seed', action='store_true', help='Force random (overrides --seed)')
    parser.add_argument('--start-time', help='Explicit HH:MM:SS start time')
    parser.add_argument('--no-csv', action='store_true', help='Do not export CSV')
    args = parser.parse_args()

    effective_seed = None if args.random_seed else args.seed
    generate_single_scene(
        template_id=args.template,
        seed=effective_seed,
        start_time=args.start_time,
        export_csv=not args.no_csv
    )
