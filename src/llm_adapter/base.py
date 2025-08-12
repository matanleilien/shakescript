from __future__ import annotations
from typing import Protocol, List, TypedDict

class ChatMessage(TypedDict):
    role: str
    content: str

class LLMClient(Protocol):
    def generate(self, messages: List[ChatMessage], model: str, temperature: float = 0.5, max_tokens: int = 512) -> str: ...
