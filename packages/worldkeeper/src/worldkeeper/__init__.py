"""A fact-backed world model for narrated games."""

from .incidental import EmbellishResult, IncidentalPolicy, PhraseRouting, PropProposal, PropTemplate, TraitProposal
from .model import (
    BASE_KINDS,
    BatchItem,
    BatchResult,
    Fact,
    FactBackend,
    MemoryBackend,
    OpResult,
    SchemaError,
    ViewEntry,
    World,
    WorldSchema,
)
from .state_export import diff_states

__all__ = [
    "BASE_KINDS",
    "BatchItem",
    "BatchResult",
    "EmbellishResult",
    "Fact",
    "FactBackend",
    "IncidentalPolicy",
    "MemoryBackend",
    "OpResult",
    "PhraseRouting",
    "PropProposal",
    "PropTemplate",
    "SchemaError",
    "TraitProposal",
    "ViewEntry",
    "World",
    "WorldSchema",
    "diff_states",
]
