# Causes of the screen failures

Part of [the new game plan](../new-game-plan.md).

### Causes, rather than another list of patches

| Layer | Diagnosis | Confidence / what remains unknown |
| --- | --- | --- |
| Prompt | “List each change the player is trying to make” mixes attempted action with resulting state. The model writes `examined`, `read`, `on` and `held` as state values despite instructions to use listed states. | The mismatch is observed. Whether simpler material fixes it needs a new held-out test. |
| Proposal format | Free-text states, interchangeable thing/person handles, model-selected placement relations and implicit-player travel permit avoidable mistakes. The format asks for mechanics while giving little room for a successful observation with no physical change. | Structural weakness confirmed. A better schema improves legality, not understanding by itself. |
| Validation | Dropping a whole invalid command is coherent, but turns successful clue selections into failures. Silently dropping only bad deltas would instead release some falsely selected clues. | Direct consequence of the contract; neither shortcut is a solution. |
| World model | It correctly rejects undeclared state. It cannot know that a badge request is not an observation of suspicious behavior, or that an order was addressed to someone else. | This is a boundary, not a World bug. Do not add action semantics to World. |
| Story material | Overbroad earning conditions, narration supplied as NPC speech, and stale delivery descriptions encourage wrong outputs. Some false selections also occur with existing conditions. | Payload causes are visible; attribution of all misses to wording is unproven. |
| Model | This prompt/model pair fails fine distinctions and sometimes produces invalid JSON. | No evidence proves every model fails, or that changing models solves it. |
| Test design | Target-only and clue-only scores omit the actual transaction; expected-state injection hides compound failures; setup prerequisites and prose-only scoring are incomplete. | Settled offline. Fix these before any comparison. |

The current Worker ignores `response_format` for this 70B model. Adding a JSON-schema argument is not an implemented enforcement mechanism, and constrained JSON would still permit a valid but wrong clue.
