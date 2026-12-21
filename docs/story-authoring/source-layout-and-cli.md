# Source layout and the story CLI

Part of [story authoring](../story-authoring.md).

## Rules for editing

- Change story source only with `python -m storygame.story_cli`, then run
  `python -m storygame.runtime.entry_snapshots write` to refresh the entry
  snapshots. `python -m storygame.runtime.sync_derived [--check]` rebuilds or
  verifies every derived file together. CI runs `story_cli fmt --check`.
- Name people by first name in story text. Use `$name` variables from the
  catalog (`$player`, `$friend.first`, `$friend.last`) and catalog `terms`
  instead of repeating a literal; the compiler resolves them before building.
- A scene may define `lines:`, a mapping of reusable single-line text by
  identifier. Any string in that scene or its `.match.yaml` may use
  `$lines.<id>`. The compiler resolves it and does not keep the block.
- Read the [world-model grounding guide](../world-model-grounding.md) before
  declaring or placing any place, thing or character.

## Commands

Every command takes `--story <id>` (default: the shipped story) and `--json`.

| Command | Use |
| --- | --- |
| `show <address>` | Print one authored record |
| `set <address> <yaml>` | Edit one value; `--add` and `--drop` change list entries |
| `new fact\|beat\|claim\|item\|character\|connection\|clue` | Create a record in the right files |
| `drop <address>` | Remove one mapping entry |
| `rename`, `rename-many` | Rename a story identifier everywhere it is used |
| `impact <address>` | List what sets and reads a record |
| `names` | Check or convert literal character names |
| `add-name` | Add a catalog name definition |
| `lock`, `expand` | Refresh or materialize the generated matching entries |
| `fmt [--check]` | Format source |
| `parity` | Compare a source scene with the frozen legacy package fixture |

Addresses look like `scene:1A.entry`, `item:<id>.<field>`,
`variant:<reveal>/<variant>.<field>`, `catalog:places.<id>` and
`catalog:disclosure_guards.<id>`.

## Scene file

A scene's top-level keys: `scene`, `location`, `objective`, `freytag_phase`,
`situation`, `pressure`, `turns` (`min`, `nudge`, `handoff`),
`scripted_opening`, `companions`, `participants`, `items`, `setting`,
`prop_pool`, `entry`, `entry_additions`, `entry_claims`, `brief`, `outline`,
`facts`, `placements`, `beats`, `reveals`, `bridge`, `incidents`, `exit`,
`order`, `wants`, `pressure_moments` and `lines`.

`outline` holds the human-readable beats (`id`, `anchor`, `title`, 3 to 7
`details`, `prose`); `brief` and the outline are rendered into reader-only
scene prose. Reveals point back to outline beats through `from_outline`.

Each scene has one `exit` with an `id`, the target scene `to`, a `priority`,
`when_all` fact conditions, optional `needs` (an item that must exist, be held
or be within reach) and the `bridge` text shown on the move. Each scene
declares its own `turns` window; see [pacing and incidents](pacing-and-incidents.md).

## Loading

`storygame.story_package.load_story_package(path)` returns the validated
package. When `ownership.yaml` marks the catalog and scenes as compiled, it
compiles `source/`; the older Markdown loader remains only for the frozen
parity fixtures under `tests/fixtures/parity/`. The loader never interprets
player text and adds no story-specific runtime branch.

The protagonist starts in the scene's location unless the scene places the
protagonist elsewhere. Things the protagonist carries move with the protagonist
when the scene changes.
