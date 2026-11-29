# What the screens showed

Part of [the new game plan](../new-game-plan.md).

## 1. What the screens actually establish

Sources: [frozen rules](../outcome-prototype/screens-prereg.md), [exact requests](../outcome-prototype/screens-run/payloads.jsonl), [replies](../outcome-prototype/screens-run/replies.jsonl), [draft prompt](../outcome-prototype/screens/interpreter_system.txt), builder/scorer ([retired](../../docs/retired-code.md)), and [previous analysis](../outcome-prototype/screens-results.md).

I checked the recorded proposals and narrator replies against their prompts and reviewed the World operations. I also rebuilt the disposable story copies offline and reran `screens-run/refusals.py`. This confirmed **168 scored interpreter replies: 10 unusable, plus 60 with an invalid state value or travel to a thing**. This is a partial validation audit, not proof that the remaining 98 pass a complete turn.

| Finding | Confirmed meaning and limits |
| --- | --- |
| Fixed things | The drawer command returned `impossible` with no proposed change 6/6. This does not move a fixed thing, but it misses the contract's engine-owned free refusal. Detaching the door produced unsupported state values 6/6; whether that command should be encoded as movement is itself underspecified. |
| Compound commands | Targets were correct in 60/60 replies, but second-piece prompts were supplied the expected first-piece state and targets. This is not an autonomous sequential-play result. Unsupported `beside` and `around` relations made two lines fail. |
| Clue selection | Correct attempts selected their clue 36/36. Near misses selected a wrong clue 24/36. These are proposal-field counts, not successful turns. Under the draft's all-or-nothing validation, all 24 correct radio/card replies lose their clues along with invalid changes. |
| Wrong but mechanically plausible | The badge-number request selected the officer clue 6/6 with an otherwise permitted `address` operation. Ordering officers outside proposed player travel 3/6. World validity alone cannot detect either error of meaning. |
| Errors beyond the three new conditions | Picking up the phone selected reading its text 3/6; placing it on the workstation selected examining that workstation 6/6; searching inside the drawer selected searching the kitchen/back door 6/6. Rewording only the three new earning sentences does not cover the observed problem. |
| Drawer state | Saved prose labels show 0/24 clear gap denials with state versus 5/24 without it, with one borderline state reply. But 7/8 state replies to examining the drawer mention the gap before the appended gap delivery. State helps continuity; it does not solve repetition. |
| Held inventory | With the extra narrator line, 18/24 mention the phone, one puts it down, and one ambiguously picks up an already-held phone. Without the line, none mentions it: the original defect did not reproduce. This supports revisiting narrator projection, not hiding custody from interpretation. |

Corrections and qualifications to the earlier report:

- Strict JSON parsing finds three malformed narrator replies: screen 3 `G3/state/7`, screen 4 `H1/without/1` and `H1/without/3`, all with unescaped quotations. Thus “screen 3 passed” describes the saved prose labels, **not the preregistered strict-JSON rule**. “No errors” must be limited to transport/recorded request errors. Do not silently repair those replies when calculating reliability.
- The officer recites third-person narration in 7/24 current replies and 14/24 state replies: 21/48 pooled, not 21/48 in the state arm. The prompt explicitly offers the sentence as speech. `_speaker_constraint_lines` in `storygame/runtime/cloudflare.py` uses `item.get('spoken', item['statement'])`; `_speaker_contexts` supplies no spoken override when none is authored. This is an identifiable prompt-material defect, not evidence that all NPC dialogue needs a new judge.
- Authored phone text says “is still here - damaged a bit.” A held phone can still be here; that phrase alone does not prove a custody contradiction. Its condition and discovery framing still need comparison against current facts. Appended text belongs in the final-turn assessment.
- `World.set_axis` accepts only declared poles/aliases and otherwise returns `value does not match an axis`. The refusal count of 60 is reproduced; the earlier count of 79 is not supported by the stated contract.
- There are 272 recorded calls, including eight unscored smokes. Saved Worker counter snapshots rise from zero to $0.146116. Per-row estimates sum to about $0.18907; these are different measurements. No live billing check was made here.
- These are highly repetitive samples from one prompt and one model. Screens 3/4 use current-engine narration, not the unbuilt replacement. No full-path adoption, latency or fun gate has been measured.
