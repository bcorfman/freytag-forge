import json, socket
from copy import deepcopy
from pathlib import Path
def _no(*a, **k): raise RuntimeError("network blocked")
socket.socket.connect = _no
from storygame.runtime.contracts import NarrationSegment, ResolvedTurnProposal, StoryEventProposal
from storygame.runtime.state import RuntimeState
from storygame.runtime.validation import ProgressionValidator
from storygame.runtime.world_model import world_for
from storygame.story_package.loader import load_story_package
PACKAGE = load_story_package(Path("data/stories/continuity-initiative"))
V = ProgressionValidator(PACKAGE)
ROUTES = {r.id: r for r in PACKAGE.storylet_routes.storylets}
def start():
    s = RuntimeState.bootstrap(PACKAGE)
    s.active_event_ids.update(r for r in ROUTES if r.startswith("SL-1A"))
    return s
def event(kid):
    k = PACKAGE.knowledge_indexes.by_id[kid]
    r = ROUTES[k.source.storylet_id]
    real = next(x for x in r.realizations if x.id == k.source.realization_id)
    return StoryEventProposal(event_id=r.id, realization_id=real.id, knowledge_ids=(kid,),
        operations=tuple(V._route_operation(o) for o in real.operations))
def proposal(*kids):
    return ResolvedTurnProposal(segments=(NarrationSegment(kind="narration", text="x"),),
        selected_knowledge_ids=kids, events=tuple(event(k) for k in kids))
def commit(s, *kids):
    s.apply_proposal(proposal(*kids)); s.turn_index += 1
def world(s): return world_for(s.package, s.facts)
