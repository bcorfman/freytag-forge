# Story authoring

A story is a directory of declarative YAML under `data/stories/<story>/source/`.
The compiler (`storygame.story_source.compiler.compile_source_tree`) turns it
into an immutable `StoryPackage`; the loader rejects unknown references,
malformed YAML, invalid timing, ambiguous transitions and cyclic scene
dependencies before a package can reach runtime. Prose is scene-local model
guidance, never runtime truth.

| File | Holds |
| --- | --- |
| `source/story.yaml` | Title, genre, protagonist, time budget, the ordered scene list, acts |
| `source/catalog.yaml` | Places, characters, groups, items, kinds, props, connections, names, terms, protected knowledge, disclosure guards, story breaks, and passages |
| `story_breaks` | Optional list of `id`, `scene_id`, `thing`, `holder`, `fact`, `warning`, and optional `also_sets` fact-to-bool records in `source/catalog.yaml` |
| `passages` | Optional list of `id`, `scene_id`, and `notes` records, with conditional `if_command`, `when`, `holding`, and `present` fields; `tells` may name a discovery, and `sets` plus `words` may connect the passage to a fact, in `source/catalog.yaml` |
| `source/scenes/<id>.yaml` | One scene: objective, entry text, participants, placements, facts, pacing beats, reveals, bridge events, exit |
| `source/scenes/<id>.match.yaml` | That scene's claim and delivery matching data (aliases, action evidence, `must_convey`, `leak_terms`) |
| `ownership.yaml` | Which parts are compiled from source; the loader dispatches on it |
| `entry/*.json`, `fingerprint.json` | Generated entry snapshots; never edit by hand |

Edit source only with the story CLI, then rebuild the derived files. See
[source layout and the story CLI](story-authoring/source-layout-and-cli.md) for
the commands.

## Detail files

- [Source layout and the story CLI](story-authoring/source-layout-and-cli.md): read this before editing any story source, or when adding a scene, fact, beat, item or character.
- [World and placement](story-authoring/world-and-placement.md): read this when defining places, items, characters, groups, placements, companions, seats, contents or world facts.
- [Knowledge and disclosure](story-authoring/knowledge-and-disclosure.md): read this when defining reveals, evidence, delivery text, reach, guarded vocabulary, cues or voiceability.
- [Pacing and incidents](story-authoring/pacing-and-incidents.md): read this when authoring pacing windows, pressure beats or incident decision windows.
- [Route guarantees and resolutions](story-authoring/route-guarantees-and-resolutions.md): read this when validating required reveals, bridge events or resolution events.
- [Incidental props and facets](story-authoring/incidental-props-and-facets.md): read this when declaring harmless incidental props or cosmetic facets.
- [Catalog terms](story-authoring/catalog-terms.md): read this when one authored thing's wording must change as a unit.
