"""A fact-backed world model for narrated games."""

from .incidental import EmbellishResult, IncidentalPolicy, PhraseRouting, PropProposal, PropTemplate, TraitProposal
from .memory import Commitment, Remembered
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
from .names import everyday_name
from .state_export import diff_states

__all__ = [
    "BASE_KINDS",
    "BatchItem",
    "BatchResult",
    "Commitment",
    "EmbellishResult",
    "Fact",
    "FactBackend",
    "IncidentalPolicy",
    "MemoryBackend",
    "OpResult",
    "PhraseRouting",
    "PropProposal",
    "PropTemplate",
    "Remembered",
    "SchemaError",
    "TraitProposal",
    "ViewEntry",
    "World",
    "WorldSchema",
    "diff_states",
    "everyday_name",
]
