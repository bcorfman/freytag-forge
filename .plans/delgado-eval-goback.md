# route goback

## > Call Josie's name.
Claire calls out Josie's name, but the house remains quiet. There is no response.

`scene=1A turn=1 card_with=None  stops=[(None, [])] requests=1`

## > Search the kitchen for signs of a struggle.
Claire scans the kitchen, taking in the overturned chair, the crumpled manuscript pages on the floor, and Josie's phone lying on the kitchen floor. The reading glasses are unbroken beside the manuscript pages, but the scene looks disordered. She notices the workstation is undisturbed, with the mug of tea still steaming and the drawer closed.

`scene=1A turn=2 card_with=None  stops=[(None, [])] requests=2`

## > Examine the back door.
The frame is split around the deadbolt. The bolt is still thrown. The splinters around the frame point outward. The door was broken from inside. Claire thinks of the chair lying almost neatly on its side, and the pages crumpled but not torn. The tablet and work bag are gone. She doubts Josie left on her own.

`scene=1A turn=3 card_with=None  stops=[(None, [])] requests=3`

## > Read the manuscript pages on the floor.
The tea on the workstation is faintly warm. Her unbroken reading glasses lie on the floor beside the manuscript pages, which are marked in red pen. She never goes anywhere without them. Fresh initials are scratched into the drawer at Josie's workstation. In college they used to leave notes for each other under desk drawers.

`scene=1A turn=4 card_with=None  stops=[(None, [])] requests=4`

## > Read the kitchen calendar.
On the wall calendar Saturday is circled in her handwriting: C, lemon cake. It is Claire's birthday. The photograph beside it shows the two of them laughing at a lake.

`scene=1A turn=5 card_with=None  stops=[(None, [])] requests=5`

## > Look at Josie's workstation.
Claire looks at Josie's workstation, taking in the mug of tea, the drawer markings, and the overall arrangement of the space. The tea is faintly warm, and the drawer markings seem to be a scratch on the drawer front. The workstation appears to be tidy, except for the mug and the manuscript pages on the floor. A federal emergency patrol pulls up outside Josie's house. An officer gets out, looks the street over once, and walks to the front door.

`scene=1A turn=6 card_with=None  stops=[(None, [])] requests=6`

## > Watch the officer.
Claire stands at the back door, watching as the officer stands at the gate, eyeing the house. She can see her truck parked at the curb behind him and hears the distant sound of sirens from the next street. The kitchen around her is quiet, with the faintly warm mug of tea on the workstation and the manuscript pages strewn across the floor. The front door opens. An officer walks in, looks Claire over, and checks her against a printed list. Whatever he finds there, he lets her be and heads straight for Josie's workstation.

`scene=1A turn=7 card_with=None  stops=[(None, ['name_not_available'])] requests=8`

## > Ask the officer why he is here.
Claire turns to the officer, who is now standing at Josie's workstation, and asks him why he is here. The officer looks up from the manuscript pages and the mug of tea, his expression neutral. The officer tugs at the workstation drawer. It sticks. Frustrated, he rams it back into place with the heel of his hand, and it sits high in its frame. A thin gap shows beneath its lower edge, wide enough for Claire's fingers. He never looks down. Only Claire sees it.

`scene=1A turn=8 card_with=None  stops=[(None, [])] requests=9`

## > Search the gap under the drawer.
Claire's fingers find something taped beneath the drawer. She peels it loose, and the tape rasps. It is Josie's memory card, and she pockets it. Josie always knew where Claire would look. Her laptop is still out in her truck. The officer turns at the sound. "What have you got there?" His hand is already out. The officer plants himself between her and the front door and holds out a gloved hand. "Whatever you just took from that desk. Let's see it, ma'am. Right now."

`scene=1A turn=9 card_with=player key_evidence_recovered stops=[(None, [])] requests=10`

## > Give the memory card to the officer.
Josie hid this where only Claire would look. If Claire gives it to the officer, she may never learn what it says, and the story will go another way. Continue, or go back?

`scene=1A turn=9 card_with=player key_evidence_recovered stops=[('warning', [])] requests=11`

## > !go_back
Claire holds back, and that is not done.

`scene=1A turn=9 card_with=player key_evidence_recovered stops=[('warning', [])] requests=11`

## > Keep the card and step past the officer.
Claire decides to keep the memory card and attempts to step past the officer, who is still holding out his gloved hand. The officer's eyes narrow, and he takes a step to block her path, his hand still outstretched. "Whatever you just took from that desk. Let's see it, ma'am. Right now," he repeats, his tone firm. Claire stands her ground, the memory card clutched in her hand, and the officer's gaze falls to it, then back to her face. The officer's radio barks an urgent call, and he swears under his breath. "Don't leave, ma'am. I'll be back for that." On his way out, Claire hears him stop at her truck and read its license number into his radio, one letter at a time. Then the patrol pulls away from the curb.

`scene=1A turn=10 card_with=player key_evidence_recovered patrol_departed stops=[(None, [])] requests=13`

## > Go out to my truck.
Claire walks from the kitchen to her truck, her eyes fixed on the curb where the patrol car just left. She passes through the open front gate of Josie's house and steps down to the sidewalk, the sounds of sirens from the next street filling the air. As she approaches her truck, she notices Frank, the elderly neighbor, watching her from the fence between the yards. Other patrols are checking parked vehicles down the block. Claire gets into the driver's seat of her truck. Claire's laptop sits on the center console.

`scene=1A turn=11 card_with=player key_evidence_recovered patrol_departed stops=[(None, [])] requests=14`

## > Read the card on my laptop.
The card holds Josie's saved files and a damaged recording. Josie titled the folders after their old dorm, so only Claire would read them as a message. The recording warns, "Do not trust the emergency broadcasts." The files name the Continuity Initiative and point to a dead drop at a bench in the park.

`scene=1A turn=12 card_with=None key_evidence_recovered federal_program_known patrol_departed stops=[(None, [])] requests=15`

## > Drive to the park.
Down the street, the patrol car that left is turning back toward Josie's house. Claire heads for the park by the back streets, avoiding checkpoints and emergency patrols. The park is quiet enough for Claire to hear the loudspeaker clearly. A bicycle stands on its kickstand. At the fence, an empty leash pulls tight in the wind. The bench where Josie met her source is just off the service path. Across the path a man looks up when Claire stops at it. There is nobody else left for him to be watching.

`scene=1B turn=13 card_with=None key_evidence_recovered federal_program_known patrol_departed stops=[(None, ['player_named_creation'])] requests=16`

## > Search under the bench.
Claire reaches under the bench and comes up with a transit token, a handwritten number sequence and Josie's photograph. Three square notches bite into the token's edge. On the paper, a pencil rubbing of that edge sits beside a row of numbers. Below it, Josie has underlined C-118-07 twice. Claire pockets all three. Across the path the man takes one step toward the bench and stops.

`scene=1B turn=14 card_with=None key_evidence_recovered federal_program_known patrol_departed stops=[(None, [])] requests=17`

{'requests': 17, 'chars_in': 146499, 'chars_out': 9131} estimated $0.0159