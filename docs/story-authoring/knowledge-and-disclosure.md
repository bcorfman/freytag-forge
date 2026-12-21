# Knowledge and disclosure

Part of [story authoring](../story-authoring.md).

## Where each piece lives

A scene's `reveals` list holds the things the player can learn. Each reveal has
an `id`, a `storylet_id`, a `title`, `guidance` (a pressure role, a `window` of
`earliest_turn`, `target_turn` and `latest_turn`, `available_while` conditions
and `boundaries`), `from_outline` beats, and `variants`. A variant is one
earnable realization. It commits facts and carries the claim data below.

`<scene>.match.yaml` holds the matching data for each claim, keyed by claim id:
`aliases`, `action_evidence`, `must_convey`, `leak_terms` and `not_yet_known`.
`story_cli lock` and `expand` keep the generated entries in step.

## Disclosure policy

An entity with no `disclosure` setting uses the legacy policy. `public` makes
its name and aliases ordinary words. A secret should use a `disclosure_guards`
entry in the catalog with its `terms` and an `unlock_fact`. Choose the policy
deliberately for each new declaration. `protected_knowledge` and
`protected_entities` list what no narration may name until it is earned.

## Variant fields

- `text` is the authored sentence appended when the reveal is delivered by
  handoff. It must state every `must_convey` group and must contain no package
  ids or bookkeeping labels. It is never sent to the narrator.
- `text_when` is a list of `{when, text}` replacements chosen by facts already
  true when the reveal is projected. No match uses `text`; exactly one match
  replaces it; several matches fail closed and omit the candidate. A variant
  changes wording only, never eligibility, effects, source, matching or
  completion.
- `earn_when` is one short, player-safe fragment describing the in-world action
  that earns the claim. It is shown only with an already eligible candidate and
  guides the narrator; it never commits a fact or replaces validation.
- `draft_exact_handoff: true` lets the draft runtime deliver an eligible
  realization when its action evidence groups match the entire command in
  order. Use specific target names. The matcher can skip articles and an
  initial "please." The realization requires authored delivery text and
  `earn_when`. On a turn with no other proposed changes, the authored
  observation supplies the prose for that command.
- `reach` lists world items, characters or groups the protagonist must be
  together with. The loader validates every id, and the runtime checks reach
  after prerequisites and before source activation.
- `voiceable: false` marks a statement that records what the player did, so a
  present non-player character does not repeat it as speech. Default true.
- `speaker_text` gives per-speaker first-person lines, written in the story
  and never prompted.
- `audience`, `repeatable`, `shown_once`, `recalled_by`, `helps_exit`,
  `entities`, `relevance`, `boundaries` and `not_yet_known` tune who may hear
  it, how often, and when it is recalled.

## Matching

`action_evidence` is typed data for an exact action matcher. Each inner list
holds conservative equivalent phrases, and every non-empty list must match the
player's action. Keep aliases narrow and author-reviewed.

```yaml
action_evidence:
  - [recover, retrieve]
  - [damaged recording, interrupted message]
  - [listen, play]
must_convey:
  - [damaged recording]
  - [emergency broadcasts]
```

When several reveals match a command, the one with the most evidence groups is
delivered; equal matches deliver none. A reveal whose evidence matches is
offered first. Optional ambient reveals use priority -1 so they never push a
story-critical reveal (priority 0 or higher) out of the four offered
candidates. Give a reveal exactly the evidence groups its plain command needs.

`leak_terms` lists vocabulary that narration must guard before the knowledge is
earned. Every multi-word phrase is blocked; single-word entries are not
enforced. When absent, aliases and multi-word `must_convey` phrases are
guarded. An empty list means no guarded vocabulary. If the player already types
a guarded form in the current command, repeating it in narration is not a new
leak; an unearned person, place or thing is still refused.

### Delivery restatement audit

A delivery sentence must add what the placement text, thing names and the
player's own command have not said. Never open with the placement text. The
audit flags a sentence at least 60 percent covered by its reach entities'
names and placement text.

## Cues and fact delivery

A fact's `delivery` record names a `source_kind` and `source_entity`, a
`fallback_text`, and optional `cue_text`, `escalation_text`, `nudge_text`,
`skip_cue_when`, `cue_requires`, `cue_where` and `costs`.

- `cue_text` is one or two short sentences about a concrete thing the player
  can already see or has been told in that scene. It points toward the missing
  fact without stating it. The runtime shows at most one cue after the scene's
  nudge turn and records each cue once per scene visit.
- `escalation_text` is a stronger pointer shown later in the same visit if the
  cue goes unanswered; `cue_text` is reused when there is none.
- `skip_cue_when` suppresses only the first cue while its fact predicates hold.
- `cue_requires` holds the first cue until its fact predicates match. Use
  `cue_where` when the player must be in a particular place to receive it.
  The draft turn publishes a place-bound first cue after the action and any
  authored beat that lands on the same turn.
- A fact asserted by a pacing event needs no `cue_text`; its deadline delivery
  remains the path that makes the fact true.
- `costs` that a delivery charges in an incident scene cannot duplicate that
  incident's outcome costs.
