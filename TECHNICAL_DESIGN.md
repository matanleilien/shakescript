# Shakescript – Technical Design Document

Status: Draft (v0.2)
Date: 2025-08-11
Owner: (to assign)

---
## 1. Purpose
Provide a detailed technical design for a local-first (eventually) radio network voice traffic simulation system ("Shakescript"). Initial MVP uses Python + JSON storage + hosted LLM API that can later be swapped to an equivalent fully local open‑weights model without changing higher-level code.

---
## 2. Goals (MVP)
1. Generate multi-day radio traffic scripts for a defined network scenario.
2. Deterministic hierarchical data structure: Days → Scenes → Transmissions.
3. Scene bank with three types: RIGID (scheduled), FLEX (bounded frequency), FREE (ad hoc).
4. Basic scheduler (place rigid → allocate flex → fill free) with global scene & transmission indexing.
5. Transmission text generation: template-based baseline + optional LLM enhancement.
6. CLI interface for generating and exporting scripts (JSON + Markdown).
7. Clear separation between domain logic and LLM integration so that hosted/local swap is trivial.

---
## 3. Non-Goals (MVP)
- Audio synthesis (TTS)
- Web UI
- Automated parsing of free-form frequency descriptors
- Advanced semantic realism (emotion modeling, noise simulation)

---
## 4. High-Level Architecture
```
+---------------------------+
|         CLI (click)       |
+-------------+-------------+
              |
              v
+---------------------------+
| Application Services      |
| - ScenarioLoader          |
| - ScriptGeneratorFacade   |
| - ExportService           |
+-------------+-------------+
              |
              v
+---------------------------+
| Domain Core               |
| - Models (pydantic)       |
| - Scheduler               |
| - TransmissionGenerator   |
| - SceneBank               |
+-------------+-------------+
              |
      +-------+--------+----------------+
      |                |                |
      v                v                v
+-----------+   +--------------+  +-------------+
| JSON I/O  |   | LLM Adapter  |  | RNG/Config  |
+-----------+   +--------------+  +-------------+
                      |
                      v
             +--------------------+
             | Hosted API (Phase) |
             | Local Inference    |
             | (Later, same model)|
             +--------------------+
```

---
## 5. Technology Choices
- Language: Python 3.11+
- Packaging: minimal (single src/ directory); optional Poetry later.
- Dependencies (initial):
  - pydantic (data models & validation)
  - click (CLI)
  - PyYAML (if YAML adopted later; currently JSON focus)
  - python-dateutil (time parsing)
  - httpx (async capable HTTP client)
  - rich (optional pretty output)
- LLM Model Family: Meta Llama 3 (e.g., 8B) – rationale: widely hosted; open weights for future local inference (llama.cpp / HF transformers). Hosted Phase: provider endpoint (abstracted). Local Phase: runner implementing same interface.

---
## 6. Data Model (Logical)
Entities:
- Actor { id, callsign, speaker_type(Enum: STRONG|WEAK|DYNAMIC), notes? }
- NetworkScenario { id, title, story, main_actors[], secondary_actors[] }
- SceneTemplate { id, type(Enum: RIGID|FLEX|FREE), description, frequency_descriptor(free_text), constraints? { fixed_times[], occurrences_per_period { per: 'day'|'week', min, max }, priority?, tags[] } }
- Script { id, scenario_id, days[] }
- Day { index (1-based), scenes[] }
- Scene { global_index, day_index, template_id?, type, description, start_time (HH:MM:SS), transmissions[] }
- Transmission { global_index, scene_index, start_time, actor_id, text }

All persisted as JSON with stable field names for forward compatibility.

---
## 7. File Formats
Directory layout (planned):
```
shakescript/
  src/
    models.py
    scene_bank.py
    scheduler.py
    generation.py
    llm_adapter/
      __init__.py
      base.py
      hosted.py
      local.py (future)
    services.py
    cli.py
    config.py
    utils/time.py
  data/
    scene_bank.json
    scenario_examples/
      patrol_scenario.json
  outputs/
    (generated scripts)
  TECHNICAL_DESIGN.md
```

Example scene_bank.json (excerpt):
```json
{
  "version": 1,
  "templates": [
    {
      "id": "rigid_check_hourly",
      "type": "RIGID",
      "description": "Hourly comms check",
      "frequency_descriptor": "Once every hour during active hours",
      "constraints": { "fixed_times": ["08:00:00", "09:00:00", "10:00:00"] }
    },
    {
      "id": "flex_supply_arrival",
      "type": "FLEX",
      "description": "Supply arrival event",
      "frequency_descriptor": "1-2 times per week daytime",
      "constraints": { "occurrences_per_period": { "per": "week", "min": 1, "max": 2 } }
    },
    {
      "id": "free_incident_sighting",
      "type": "FREE",
      "description": "Suspicious figure sighting",
      "frequency_descriptor": "ad hoc"
    }
  ]
}
```

---
## 8. Scheduling Algorithm (MVP)
Input parameters:
- num_days
- min_scenes_per_day, max_scenes_per_day
- optional template_subset

Steps per run:
1. Load scenario + scene bank.
2. For each day:
   a. Instantiate rigid scenes: for each rigid template fixed time → create scene object.
   b. Determine target scene count (random in [min,max]).
   c. Determine how many flex scenes allowed (respect occurrences_per_period across horizon; maintain counters). Insert at random eligible timeslots.
   d. Fill remaining with free scenes (random selection w/out exceeding any soft constraints like duplicates if we later add).
   e. Assign scene start times (for non-rigid: choose within day active window, ensure non-overlap by sorting & applying minimum gap e.g. 5 min).
3. After all days: assign global scene indices (1..N).
4. Generate transmissions for each scene.
5. Assign transmission timestamps (relative increments inside the scene, ensure monotonicity).

Time representation: naive HH:MM:SS per day; day separation implicit. Future: absolute datetime with base_date.

Conflict resolution:
- If random placement collides with existing start time, shift forward by minimal gap (configurable) or pick another slot (bounded retries).
- If cannot satisfy flex min occurrences by penultimate day, force insertion in remaining slots.

---
## 9. Transmission Generation
Modes:
1. Template Mode (default): patterns with placeholders {actor}, {other_actor}, {scene_keyword}.
2. LLM Mode (optional flag): Prompt assembly:
   - System: instructions + style rules (extracted list).
   - User: JSON block containing scenario summary, actors (callsign + trait), scene description, required max transmissions and formatting rule (one line per transmission: CALLSIGN: text).

Post-processing:
- Parse lines; validate format regex: ^([A-Z0-9_\-]{2,}): .+
- Filter unknown callsigns.
- Enforce max length per transmission (config e.g. 120 chars).
- Re-index transmissions.

Randomness & Reproducibility:
- All randomness from a central RNG seeded via config (seed override flag in CLI).

---
## 10. LLM Integration Abstraction
Interface (pseudo):
```python
class LLMClient(Protocol):
    def generate(self, messages: list[ChatMessage], model: str, temperature: float, max_tokens: int) -> str: ...
```
- hosted.py implements API call (provider-agnostic via url + headers in config).
- local.py (future) uses either llama.cpp subprocess or transformers pipeline.
- Model name (e.g., "meta-llama-3-8b-instruct") stored in config; identical for both backends.
- Failover path: if LLM unavailable → fallback to template generation (log warning).

---
## 11. Configuration
config.json example:
```json
{
  "model": {
    "provider": "hosted",
    "name": "meta-llama-3-8b-instruct",
    "endpoint": "https://api.example.com/v1/chat/completions",
    "api_key_env": "SHAKESCRIPT_API_KEY",
    "temperature": 0.5
  },
  "generation": {
    "max_transmissions_per_scene": 8,
    "min_transmissions_per_scene": 2,
    "max_transmission_length": 120
  },
  "scheduling": {
    "day_active_window": { "start": "07:30:00", "end": "23:00:00" },
    "min_scene_gap_minutes": 5
  },
  "random_seed": 1337
}
```

---
## 12. CLI Design
Commands:
- shakescript init-scenario --outfile scenario.json
- shakescript list-templates
- shakescript generate --scenario scenario.json --days 5 --min 6 --max 10 --out script.json [--llm]
- shakescript export --script script.json --format markdown --out script.md
- shakescript validate --script script.json
- shakescript config-path

Global options:
- --config path/to/config.json
- --seed 42 (overrides config)

---
## 13. Validation Rules
- Unique IDs (actors, templates).
- Scene indices strictly increasing; transmission indices strictly increasing.
- All transmission actors ∈ main actors.
- Times within a day non-decreasing; inside a scene strictly increasing.
- Rigid scene required times present.
- Flex occurrences within [min,max] across period; warning if max exceeded due to enforcement of min later.

---
## 14. Testing Strategy
- Unit Tests:
  - Models: serialization round-trip.
  - Scheduler: rigid placement, flex counting, free fill counts.
  - LLM adapter: mock HTTP returning fixture.
- Property Tests (hypothesis): non-overlapping rigid times; indices continuity.
- Snapshot Tests: generated script (with fixed seed) stable except metadata version.
- Integration Test: CLI generate + validate sequence.

---
## 15. Logging & Observability
- Use standard logging with structured adapter (later). Levels:
  - INFO: scheduler decisions summary per day.
  - WARNING: flex min not met until forced; LLM fallback.
  - ERROR: unrecoverable I/O.
- Optional debug flag for verbose placement logs.

---
## 16. Performance Considerations
- Scale target (MVP): <= 14 days, <= 500 scenes total, trivial in-memory.
- Potential future optimization: precompute candidate time slots; use interval tree if collisions grow.

---
## 17. Security & Privacy
- API key only via environment variable (never persisted).
- No PII expected; if later added, ensure redaction before logging.

---
## 18. Extensibility Points
- Add new scene types: extend Enum + scheduler strategy map.
- Alternate time zones / absolute datetimes: add base_date to scenario.
- Multi-network run: batch generator orchestrating multiple scenarios.

---
## 19. Migration Strategy (Hosted → Local LLM)
1. Implement local.py backend using same LLMClient interface.
2. Add config provider: "local" with model_path.
3. Run regression: ensure output format identical (differences only in natural language content acceptable).
4. Optionally quantize model for performance (q4_k_m etc.).

---
## 20. Risks & Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Free-text frequency ambiguity | Incorrect scheduling | Defer parsing; require structured constraints for MVP |
| LLM hallucinated callsigns | Invalid transmissions | Strict regex + filtering + regeneration fallback |
| Provider downtime | Generation failure | Template fallback + retry w/ backoff |
| Large future scripts | Memory overhead | Stream export / incremental generation |

---
## 21. Open Questions
(All currently resolved / assumptions confirmed.)
1. Secondary actors speaking? -> No (only referenced).
2. Scene start time vs first transmission? -> Identical (enforced).
3. Min gap inside scene transmissions? -> Random 5–90s (configurable later) accepted.
4. Localization for time formats? -> Deferred.
5. Source style guidelines now canonical in style_guidelines_NADBAR.md (PDF deprecated).

## 22. Immediate Next Actions
- (DONE) Create initial src/ skeleton + scene_bank.json + example scenario.
- Implement models + loader + validator. (Models & loader done; validator TBD.)
- Implement scheduler MVP. (DONE)
- Implement template-based transmission generation. (DONE basic version.)
- Implement CLI generate + validate. (Generate DONE; validate pending.)
- Add validation & export features.

## 23. Version History
- v0.2 (2025-08-11): Confirmed assumptions, skeleton created.
- v0.1 (2025-08-11): Initial draft.

---
