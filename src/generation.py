"""Transmission generation integrating style guidelines (machine rules).
If style rules are available they shape patterns and enforce constraints.
"""
from __future__ import annotations
from typing import List, Optional, Dict, Any
import random
from pathlib import Path
import re
from .models import Scene, Transmission, NetworkScenario, Actor
from . import validators

STYLE_RULES_CACHE: Dict[str, Any] | None = None
STYLE_RULES_PATH = Path(__file__).resolve().parent.parent / 'style_guidelines_NADBAR.md'

MACHINE_BLOCK_START = '```NADBAR_MACHINE_RULES'
MACHINE_BLOCK_END = '```'


def _load_machine_rules() -> Dict[str, Any]:
    global STYLE_RULES_CACHE
    if STYLE_RULES_CACHE is not None:
        return STYLE_RULES_CACHE
    if not STYLE_RULES_PATH.exists():
        STYLE_RULES_CACHE = {}
        return STYLE_RULES_CACHE
    text = STYLE_RULES_PATH.read_text(encoding='utf-8')
    lines = text.splitlines()
    inside = False
    block: List[str] = []
    for ln in lines:
        if not inside and ln.strip().startswith(MACHINE_BLOCK_START):
            inside = True
            continue
        if inside:
            if ln.strip().startswith(MACHINE_BLOCK_END):
                break
            block.append(ln)
    # Very small permissive parser (key: value or key: [list])
    rules: Dict[str, Any] = {}
    for raw in block:
        if not raw.strip() or raw.strip().startswith('#'):
            continue
        if ':' not in raw:
            continue
        key, rest = raw.split(':', 1)
        key = key.strip()
        rest = rest.strip()
        # lists in [a,b,c]
        if rest.startswith('[') and rest.endswith(']'):
            inner = rest[1:-1].strip()
            if inner:
                items = [x.strip().strip('"').strip("'") for x in inner.split(',')]
            else:
                items = []
            rules[key] = items
        elif rest.startswith('{') and rest.endswith('}'):
            # naive object parse to dict of key:value strings
            inner = rest[1:-1].strip()
            obj: Dict[str, str] = {}
            for pair in inner.split(','):
                if not pair.strip():
                    continue
                if ':' in pair:
                    k2, v2 = pair.split(':', 1)
                    obj[k2.strip().strip('"').strip("'")] = v2.strip().strip('"').strip("'")
            rules[key] = obj
        else:
            rules[key] = rest.strip('"').strip("'")
    STYLE_RULES_CACHE = rules
    return rules


def generate_transmissions_for_scene(
    scene: Scene,
    scenario: NetworkScenario,
    rng: random.Random,
    min_transmissions: int = 2,
    max_transmissions: int = 8,
) -> List[Transmission]:
    rules = _load_machine_rules()
    count = rng.randint(min_transmissions, max_transmissions)
    transmissions: List[Transmission] = []
    main_actors = scenario.main_actors
    if not main_actors:
        return transmissions

    # naive timestamp increments within scene starting at scene.start_time
    base_h, base_m, base_s = map(int, scene.start_time.split(':'))
    cur_seconds = base_h * 3600 + base_m * 60 + base_s

    for i in range(count):
        actor = rng.choice(main_actors)
        content = template_line(scene, actor, scenario, rng, rules)
        # Ensure procedure ending
        if content.endswith('עבור') or content.endswith('סוף'):
            pass
        else:
            # choose ending token based on position (last maybe "סוף")
            end_token = 'עבור'
            if i == count - 1 and rng.random() < 0.3:
                end_token = rules.get('alt_end_token_for_no_reply', 'סוף')
            content = f"{content}, {end_token}." if not content.endswith('.') else f"{content[:-1]}, {end_token}."
        # Validate / remediate
        issues = validators.validate_transmission_line(f"{actor.callsign}: {content}", [a.callsign for a in main_actors])
        # simple remediation: if too many words, truncate tail
        for iss in issues:
            if iss.kind == 'length' and 'Too many words' in iss.message:
                words = content.split()
                content = ' '.join(words[:12])
        transmissions.append(Transmission(
            start_time=_advance_time(rng, i, cur_seconds),
            actor_id=actor.id,
            text=content
        ))
    # After building times adjust first to scene start
    if transmissions:
        transmissions[0].start_time = scene.start_time
        # recompute times sequentially after first
        last = base_h * 3600 + base_m * 60 + base_s
        for tr in transmissions[1:]:
            last += rng.randint(5, 60)
            h = last // 3600
            m = (last % 3600) // 60
            s = last % 60
            tr.start_time = f"{h:02d}:{m:02d}:{s:02d}"
    # assign scene indices
    for idx, tr in enumerate(transmissions, start=1):
        tr.scene_index = idx
    return transmissions


def _advance_time(rng: random.Random, idx: int, base_seconds: int) -> str:
    # initial placeholder; final adjustment done later
    h = base_seconds // 3600
    m = (base_seconds % 3600) // 60
    s = base_seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def template_line(scene: Scene, actor: Actor, scenario: NetworkScenario, rng: random.Random, rules: Dict[str, Any]) -> str:
    # Patterns excluding callsign (added externally when printing/validating) and without final procedure token
    base_patterns = [
        "מדווח מצב תקין",  # status
        "קיבל וממתין",      # acknowledgement
        "עדכון: פעילות שגרתית נמשכת",  # routine update
        "תצפית ללא שינוי",  # observation
        "מאשר"               # confirmation
    ]
    # Scene type specific tweak
    if scene.type == 'FLEX':
        base_patterns.append("אירוע זמין בשליטה")
    elif scene.type == 'FREE':
        base_patterns.append("אירוע חריג בטיפול")
    pattern = rng.choice(base_patterns)
    # Enforce word count constraints if present in rules
    max_words = int(rules.get('max_words', 12))
    words = pattern.split()
    if len(words) > max_words:
        pattern = ' '.join(words[:max_words])
    return pattern
