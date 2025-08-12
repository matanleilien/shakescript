"""Scene scheduling logic (MVP).
Currently: places rigid scenes at fixed times, then flexible, then free.
"""
from __future__ import annotations
from typing import List, Dict, Tuple
import random
from .models import (
    SceneTemplate, SceneBank, Scene, Day, Script, NetworkScenario
)
from datetime import time, timedelta, datetime

TIME_FMT = "%H:%M:%S"


def parse_time(t: str) -> time:
    return datetime.strptime(t, TIME_FMT).time()


def format_time(t: time) -> str:
    return t.strftime(TIME_FMT)


def add_minutes(t: time, minutes: int) -> time:
    dt = datetime.combine(datetime.today(), t) + timedelta(minutes=minutes)
    return dt.time()

class SchedulerConfig(Dict):
    pass


def schedule_script(
    scenario: NetworkScenario,
    bank: SceneBank,
    num_days: int,
    min_scenes_per_day: int,
    max_scenes_per_day: int,
    rng: random.Random,
    day_active_window: Tuple[str, str] = ("07:30:00", "23:00:00"),
    min_scene_gap_minutes: int = 5,
) -> Script:
    days: List[Day] = []

    rigid_templates = bank.get_templates_by_type("RIGID")
    flex_templates = bank.get_templates_by_type("FLEX")
    free_templates = bank.get_templates_by_type("FREE")

    start_window = parse_time(day_active_window[0])
    end_window = parse_time(day_active_window[1])

    flex_usage_counter = {t.id: 0 for t in flex_templates}

    for day_idx in range(1, num_days + 1):
        scenes: List[Scene] = []
        # 1. Rigid scenes
        for tmpl in rigid_templates:
            for ft in tmpl.constraints.fixed_times:
                scenes.append(Scene(
                    global_index=None,
                    day_index=day_idx,
                    template_id=tmpl.id,
                    type=tmpl.type,
                    description=tmpl.description,
                    start_time=ft,
                    transmissions=[]
                ))
        # 2. Determine target scene count
        target = rng.randint(min_scenes_per_day, max_scenes_per_day)

        # 3. Place flex scenes (simple approach: attempt each template once if within its max)
        for tmpl in flex_templates:
            occ_rule = tmpl.constraints.occurrences_per_period
            if occ_rule:
                # naive: treat entire script as a 'week'
                if flex_usage_counter[tmpl.id] < occ_rule.max:
                    # 50% chance to add this day (improve later)
                    if rng.random() < 0.5:
                        # pick random time
                        rand_minute = rng.randint(0, int((datetime.combine(datetime.today(), end_window) - datetime.combine(datetime.today(), start_window)).total_seconds() // 60))
                        st_time = add_minutes(start_window, rand_minute)
                        scenes.append(Scene(
                            global_index=None,
                            day_index=day_idx,
                            template_id=tmpl.id,
                            type=tmpl.type,
                            description=tmpl.description,
                            start_time=format_time(st_time),
                            transmissions=[]
                        ))
                        flex_usage_counter[tmpl.id] += 1
        # 4. Fill with free scenes until target
        while len(scenes) < target and free_templates:
            tmpl = rng.choice(free_templates)
            rand_minute = rng.randint(0, int((datetime.combine(datetime.today(), end_window) - datetime.combine(datetime.today(), start_window)).total_seconds() // 60))
            st_time = add_minutes(start_window, rand_minute)
            scenes.append(Scene(
                global_index=None,
                day_index=day_idx,
                template_id=tmpl.id,
                type=tmpl.type,
                description=tmpl.description,
                start_time=format_time(st_time),
                transmissions=[]
            ))

        # 5. De-conflict / sort & ensure minimal gap (simplistic)
        scenes.sort(key=lambda s: s.start_time)
        normalized: List[Scene] = []
        last_time = None
        for sc in scenes:
            cur_time = parse_time(sc.start_time)
            if last_time:
                min_allowed = add_minutes(last_time, min_scene_gap_minutes)
                if cur_time < min_allowed:
                    cur_time = min_allowed
            sc.start_time = format_time(cur_time)
            last_time = cur_time
            normalized.append(sc)

        days.append(Day(index=day_idx, scenes=normalized))

    # Assign global scene indices
    g_idx = 1
    for day in days:
        for sc in day.scenes:
            sc.global_index = g_idx
            g_idx += 1

    script = Script(id="script_1", scenario_id=scenario.id, days=days)
    return script
