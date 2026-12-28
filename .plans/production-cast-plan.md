# Production cast: different character names on Railway production

Status: built 2026-12-27 on `feat/production-cast`; `STORY_CAST` not yet set on production.

## Goal

Production shows a different set of character names from the same commit that
runs locally and on staging. No second branch. New names are never committed.

## Survey

| Place | Change? | Notes |
| --- | --- | --- |
| `source/catalog.yaml` names (6 characters) and nickname | Overridden | The only spelled-out names in story source. |
| Character bios, scene text, match phrases, titles | No | Written with `$player`, `$friend.last` and so on. |
| Initials `CJD` / `C.J.D` | **Yes** | Literal in `scenes/1A.yaml`, `scenes/1A.match.yaml`, `catalog.yaml` (about 30 lines). |
| Ids `claire_answered_on_air_3c`, `preston_speaks_3b`, `diana_hands_list_3b` | Rename | Not player text; rename by role. |
| `entry/*.json` scene starts | No | Current names baked in; production rejects `start_scene` (403). |
| `storygame/`, `worldkeeper` source, frontend source, worker | No | No name literals in runtime source. |
| Tests, bench, `.plans`, `scripts/ringer`, `deployment/` script | No | Use the default cast, which does not change. |
| Saved games on production | Note | A game in progress keeps old names in its past turns. |

Trial (scratch copy, 2026-12-27): replacing only the catalog names left no old
name in the compiled package or in the state at 3C, apart from the three ids.
The trial missed the initials, and did not inspect model requests or API replies.

## Design

- One Railway variable, `STORY_CAST`, set only on production: JSON giving, per
  character id, `name`, plus `nickname` (friend) and `initials` (player).
  Optional `narrator_bio` per character.
- Unset: current names, output identical to today.
- Set but invalid or incomplete: the app fails to start with a clear message.
  It never mixes casts.
- `web_demo` reads the variable and passes it to the package loader. Story
  tools and `entry_snapshots` never read it, so it cannot leak into committed
  files. The cast is part of the package cache key.
- Validation: all six named characters present; first names distinct; titles keep
  their shape ("Dr.", "Officer"); first and last names are single plain words;
  no clash with a declared story name.

A names file in the repo was considered and rejected: the repo is public.

## Steps (each one Ringer task, test first)

1. Make initials a catalog field used through a variable. Default text unchanged.
2. Rename the three name-bearing ids; regenerate derived files.
3. Add the cast override, its validation and `web_demo` wiring.
4. Add a test with a made-up cast: play all nine scenes and check every model
   request and API reply for any default name or initials.
5. Document `STORY_CAST` in the promotion guide.

## Rollout

Merge, let staging verify the default cast, check the new cast locally with one
playthrough, set `STORY_CAST` on the Railway production service, then promote.
Unsetting the variable restores the current names.

## Owner decisions

- Each new name keeps the character's gender (pronouns are written in the text).
- The married couple should keep a shared surname.
- Whether the bios' personal details (ages, careers, family history) change too.

## Limit

This changes what production players see. The current names stay visible in the
public repository and its history.
