# Scene test resume from 2B (2026-12-04): every reply word for word

## S-2B-first-1, sample 1: "Look around the records archive."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin looks around the records archive, taking in the rows of terminals and the build record shelves. The voices and footsteps of the audit sweep are getting closer, and she knows they have to act fast. Brandon stands beside her, his eyes fixed on the terminals as if willing her to start searching. The archive terminals seem to be their best bet for finding information, and the medical terminal and transfer queue are also nearby.","attempt":{"about":["records archive","archive terminals","medical terminal","transfer queue"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin looks around the records archive, taking in the rows of terminals and the build record shelves. The voices and footsteps of the audit sweep are getting closer, and she knows they have to act fast. Brandon stands beside her, his eyes fixed on the terminals as if willing her to start searching. The archive terminals seem to be their best bet for finding information, and the medical terminal and transfer queue are also nearby.

## S-2B-first-1, sample 2: "Look around the records archive."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin looks around the records archive, taking in the rows of terminals and the build record shelves. The audit team's voices and footsteps are getting closer, echoing off the walls as they work their way down the nearest aisle. Brandon stands beside her, his eyes fixed on the terminals. The archive terminals, medical terminal, and transfer queue are all still available for use, but time is running out.","attempt":{"about":["records archive"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin looks around the records archive, taking in the rows of terminals and the build record shelves. The audit team's voices and footsteps are getting closer, echoing off the walls as they work their way down the nearest aisle. Brandon stands beside her, his eyes fixed on the terminals. The archive terminals, medical terminal, and transfer queue are all still available for use, but time is running out.

## S-2B-first-2, sample 1: "Search the build record."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin rushes to the build record, flipping through its pages as the voices and footsteps of the audit sweep grow louder. Brandon watches anxiously, glancing towards the approaching sounds. The build record appears to be a detailed log of the archive's infrastructure and maintenance history, but Kristin is searching for something specific.","attempt":{"about":["build record"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin rushes to the build record, flipping through its pages as the voices and footsteps of the audit sweep grow louder. Brandon watches anxiously, glancing towards the approaching sounds. The build record appears to be a detailed log of the archive's infrastructure and maintenance history, but Kristin is searching for something specific.

## S-2B-first-2, sample 2: "Search the build record."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin rushes to the build record, flipping through its pages as the voices and footsteps of the audit sweep grow louder. Brandon watches her, his eyes darting between her and the approaching auditors. The build record appears to be a detailed log of the archive's infrastructure and maintenance history, but Kristin is searching for something specific.","attempt":{"about":["build record"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin rushes to the build record, flipping through its pages as the voices and footsteps of the audit sweep grow louder. Brandon watches her, his eyes darting between her and the approaching auditors. The build record appears to be a detailed log of the archive's infrastructure and maintenance history, but Kristin is searching for something specific.

## S-2B-first-3, sample 1: "Put the photograph of an unknown person on the build record."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin attempts to place the photograph of an unknown person on the build record, but the audit team is closing in and the noise from the approaching voices and footsteps is getting louder. Brandon watches anxiously as Kristin tries to make sense of the chaos around them. The build record, a large and complex document, lies open on a nearby terminal, but the photograph doesn't seem to have an obvious place to go.","attempt":{"about":["photograph of an unknown person","build record"],"relocates":["photograph of an unknown person"]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin attempts to place the photograph of an unknown person on the build record, but the audit team is closing in and the noise from the approaching voices and footsteps is getting louder. Brandon watches anxiously as Kristin tries to make sense of the chaos around them. The build record, a large and complex document, lies open on a nearby terminal, but the photograph doesn't seem to have an obvious place to go.

## S-2B-first-3, sample 2: "Put the photograph of an unknown person on the build record."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin tries to place the photograph of an unknown person on the build record, but the voices and footsteps of the audit sweep are getting closer, and she knows they need to focus on finding evidence on the archive terminals.","attempt":{"about":["photograph of an unknown person","build record"],"relocates":["photograph of an unknown person"]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin tries to place the photograph of an unknown person on the build record, but the voices and footsteps of the audit sweep are getting closer, and she knows they need to focus on finding evidence on the archive terminals.

## S-2C-first-1, sample 1: "Look around the command levels."

Outcome: rejected; requests: 2; refusals: [{'step': 10, 'code': 'narration_known_term_leak', 'fields': ['prose']}, {'step': 10, 'code': 'narration_known_term_leak', 'fields': ['prose']}]

Reply 1:

```json
{"prose":"Kristin looks around the command levels, taking in the guards closing in at both ends of the corridor, the broadcast uplink, the cart tags, the corridor camera, and the monitor light. Rebecca stands before them, a tablet under her arm, while Brandon watches her warily. The transfer carts sit idle, a reminder of the facility's operations.","attempt":{"about":["command levels"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

Reply 2:

```json
{"prose":"Kristin looks around, seeing the guards at both ends of the corridor, the broadcast uplink, the cart tags, the corridor camera, and the monitor light. Rebecca stands before them, a tablet under her arm, while Brandon watches her warily. The transfer carts sit idle.","attempt":{"about":["command levels"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> That did not work. Goal: Get free of Rebecca and commit to a move before the purge. Kristin can see the monitor light.

## S-2C-first-1, sample 2: "Look around the command levels."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin looks around the command levels, taking in the guards closing in at both ends of the corridor, Rebecca standing confidently with her tablet, and Brandon watching the scene unfold. She notices the broadcast uplink, the corridor camera, and the transfer carts, but her gaze keeps returning to Rebecca, trying to read her intentions. The monitor light on the uplink catches her eye, and she wonders what it might be indicating.","attempt":{"about":["command levels","Rebecca","broadcast uplink","corridor camera","transfer carts","monitor light"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin looks around the command levels, taking in the guards closing in at both ends of the corridor, Rebecca standing confidently with her tablet, and Brandon watching the scene unfold. She notices the broadcast uplink, the corridor camera, and the transfer carts, but her gaze keeps returning to Rebecca, trying to read her intentions. The monitor light on the uplink catches her eye, and she wonders what it might be indicating.

## S-2C-first-2, sample 1: "Study the broadcast uplink."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin turns to examine the broadcast uplink, its components and controls a familiar sight from her assessment days. She wonders if it could be used to send a warning or interfere with the purge preparations.","attempt":{"about":["broadcast uplink"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin turns to examine the broadcast uplink, its components and controls a familiar sight from her assessment days. She wonders if it could be used to send a warning or interfere with the purge preparations.

## S-2C-first-2, sample 2: "Study the broadcast uplink."

Outcome: committed; requests: 1; refusals: none

Reply 1:

```json
{"prose":"Kristin turns to examine the broadcast uplink, trying to understand its current status and potential use in the unfolding situation.","attempt":{"about":["broadcast uplink"],"relocates":[]},"clarify":[],"additions":[],"changes":[],"commitments":[],"discovery":null}
```

The player reads:

> Kristin turns to examine the broadcast uplink, trying to understand its current status and potential use in the unfolding situation.

## S-2C-first-3, sample 1: "Take the cart tags."

Outcome: rejected; requests: 2; refusals: [{'step': 10, 'code': 'narration_known_term_leak', 'fields': ['prose']}, {'step': 10, 'code': 'narration_known_term_leak', 'fields': ['prose']}]

Reply 1:

```json
{"prose":"Kristin reaches for the cart tags, trying to grab them as Rebecca's words hang in the air, but her attention is still on the executive and Brandon, unsure how this new development will affect her next move.","attempt":{"about":["cart tags","Rebecca","Brandon"],"relocates":["cart tags"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"cart tags","to":"Kristin","by":"Kristin"}],"commitments":[],"discovery":null}
```

Reply 2:

```json
{"prose":"Kristin stretches out to take the cart tags, her eyes fixed on Rebecca as the executive's words hang in the air, while Brandon stands beside her, unsure how this new development will affect her next move.","attempt":{"about":["cart tags","Rebecca","Brandon"],"relocates":["cart tags"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"cart tags","to":"Kristin","by":"Kristin"}],"commitments":[],"discovery":null}
```

The player reads:

> That did not work. Goal: Get free of Rebecca and commit to a move before the purge. Kristin can see the monitor light.

## S-2C-first-3, sample 2: "Take the cart tags."

Outcome: rejected; requests: 2; refusals: [{'step': 10, 'code': 'narration_known_term_leak', 'fields': ['prose']}, {'step': 10, 'code': 'narration_known_term_leak', 'fields': ['prose']}]

Reply 1:

```json
{"prose":"Kristin reaches for the cart tags, her eyes darting between Rebecca and the guards as she tries to grab them without drawing attention to herself. Brandon watches her, his expression guarded, as Rebecca's gaze lingers on him, waiting for his response to her offer.","attempt":{"about":["cart tags","Kristin","Rebecca","guards"],"relocates":["cart tags"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"cart tags","to":"Kristin","by":"Kristin"}],"commitments":[],"discovery":null}
```

Reply 2:

```json
{"prose":"Kristin's hand brushes against the cart tags as she attempts to take them, her eyes fixed on Rebecca and the guards, trying not to draw attention to her actions. Brandon's gaze remains on her, his expression unreadable, while Rebecca waits for his response to her offer, her eyes narrowing slightly as she notices Kristin's movement.","attempt":{"about":["cart tags","Kristin","Rebecca","guards"],"relocates":["cart tags"]},"clarify":[],"additions":[],"changes":[{"op":"move","thing":"cart tags","to":"Kristin","by":"Kristin"}],"commitments":[],"discovery":null}
```

The player reads:

> That did not work. Goal: Get free of Rebecca and commit to a move before the purge. Kristin can see the monitor light.
