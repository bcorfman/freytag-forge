# AGENTS.md

## Tech Stack

- Use Python 3.12, FastAPI, React, and the Cloudflare hosted adapter.

## Running Tests

- Follow the [testing runbook](docs/testing-runbook.md) for commands and verification procedures.
- Any test over 10 seconds must be checked as a candidate for speeding up. Whenever you write a new Pytest test, [time it](docs/testing-runbook/local-checks.md#timing-new-tests) and report any over 10 seconds, with what you found. This does not cover E2E tests.

## Tooling

- Use Serena for code discovery and symbol-level edits; use shell tools for tests, git, builds, and package managers.

## Architecture

- Start with [the PRD](docs/PRD.md); use the focused runbook and [contributor guide](docs/contributor-guide.md) for the change.
- Facts are the sole mutable truth; shared runtime stays story-agnostic and LLM-proposal-first.
- World-model logic (anything that reads or changes only world state) is a `World` method in `packages/worldkeeper` with its tests there; `storygame` only adapts and calls it.
- Edit story source only with the story CLI (`python -m storygame.story_cli`), then run `python -m storygame.runtime.entry_snapshots write`; see [runtime and authoring boundaries](docs/contributor-guide/runtime-and-authoring-boundaries.md).
- Before declaring or placing any story thing, place or NPC, or writing any narrator, match-call or judge prompt line about places, read [the world-model grounding guide](docs/world-model-grounding.md).

## Player Input

- Write every player action in tests, probes, bench scripts, and examples to the [player-input guide](docs/player-input-guide.md).

## Narrator Rules

- Write and update narrator instructions according to the [narrator-writing guide](docs/narrator-writing-guide.md).

## Fixing a Scene

- Diagnose scene misses with the proven workflow in [the scene-fixing guide](docs/scene-fixing-guide.md).

## Story Gaps

- Find and judge story gaps with [the story-gap guide](docs/story-gap-guide.md).

## Design Boundaries

- Follow the [contributor guide](docs/contributor-guide.md) for runtime boundaries, safety rules, and implementation practices.

## Plans and Releases

- Keep the active plan current and follow the [agent workflow guide](docs/agent-workflow-guide.md) and [production promotion guide](docs/railway-production-promotion.md) for staging requirements.
