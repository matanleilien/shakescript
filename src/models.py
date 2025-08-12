"""Domain data models for Shakescript.

Using pydantic BaseModel classes for validation & (de)serialization.
"""
from __future__ import annotations
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, validator

SpeakerType = Literal["STRONG", "WEAK", "DYNAMIC"]
SceneType = Literal["RIGID", "FLEX", "FREE"]

class Actor(BaseModel):
    id: str
    callsign: str
    speaker_type: SpeakerType
    notes: Optional[str] = None

class NetworkScenario(BaseModel):
    id: str
    title: str
    story: str
    main_actors: List[Actor]
    secondary_actors: List[Actor] = Field(default_factory=list)

class OccurrencesPerPeriod(BaseModel):
    per: Literal['day','week']
    min: int
    max: int

    @validator('max')
    def check_range(cls, v, values):
        if 'min' in values and v < values['min']:
            raise ValueError('max must be >= min')
        return v

class TemplateConstraints(BaseModel):
    fixed_times: List[str] = Field(default_factory=list)  # HH:MM:SS for rigid
    occurrences_per_period: Optional[OccurrencesPerPeriod] = None
    priority: Optional[int] = None
    tags: List[str] = Field(default_factory=list)

class SceneTemplate(BaseModel):
    id: str
    type: SceneType
    description: str
    frequency_descriptor: str
    constraints: TemplateConstraints = Field(default_factory=TemplateConstraints)

class Transmission(BaseModel):
    global_index: Optional[int] = None
    scene_index: Optional[int] = None
    start_time: str  # HH:MM:SS relative to day
    actor_id: str
    text: str

class Scene(BaseModel):
    global_index: Optional[int] = None
    day_index: int
    template_id: Optional[str] = None
    type: SceneType
    description: str
    start_time: str  # HH:MM:SS relative to day
    transmissions: List[Transmission] = Field(default_factory=list)

class Day(BaseModel):
    index: int  # 1-based
    scenes: List[Scene] = Field(default_factory=list)

class Script(BaseModel):
    id: str
    scenario_id: str
    days: List[Day]

class SceneBank(BaseModel):
    version: int
    templates: List[SceneTemplate]

    def get_templates_by_type(self, t: SceneType) -> List[SceneTemplate]:
        return [tmp for tmp in self.templates if tmp.type == t]
