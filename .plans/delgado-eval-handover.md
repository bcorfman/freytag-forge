# route handover

## > Call Josie's name.
Claire calls out Josie's name, but the house remains quiet. There is no response.

`scene=1A turn=1 card_with=None  stops=[(None, [])] requests=1`

## > Search the kitchen for signs of a struggle.
Claire scans the kitchen, her eyes settling on the overturned wooden chair, the crumpled manuscript pages on the floor, and Josie's phone lying on the kitchen floor. The reading glasses beside the manuscript pages are unbroken, but the scene suggests a hasty departure. Claire's gaze lingers on the workstation, where the mug of tea still steams, and the drawer, which appears to be closed and flush with the rest of the workstation.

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
Claire looks at Josie's workstation, taking in the faintly warm mug of tea and the drawer markings scratched into the drawer front. The drawer itself is flush with the workstation, and the wooden chair lies overturned beside it. She notices the manuscript pages strewn across the floor, crumpled and marked in red pen, and Josie's unbroken reading glasses on the floor beside them. A federal emergency patrol pulls up outside Josie's house. An officer gets out, looks the street over once, and walks to the front door.

`scene=1A turn=6 card_with=None  stops=[(None, [])] requests=6`

## > Watch the officer.
Claire watches the officer, Frank, through the window as he stands at the low gate, looking at the house. She wonders what he is doing here and whether he has any news about Josie's disappearance. The front door opens. An officer walks in, looks Claire over, and checks her against a printed list. Whatever he finds there, he lets her be and heads straight for Josie's workstation.

`scene=1A turn=7 card_with=None  stops=[(None, ['name_not_available'])] requests=7`

## > Ask the officer why he is here.
Claire approaches the officer at Josie's workstation and asks him why he is here. The officer looks up from the manuscript pages, his eyes narrowing slightly as he considers her question. The officer tugs at the workstation drawer. It sticks. Frustrated, he rams it back into place with the heel of his hand, and it sits high in its frame. A thin gap shows beneath its lower edge, wide enough for Claire's fingers. He never looks down. Only Claire sees it.

`scene=1A turn=8 card_with=None  stops=[(None, [])] requests=8`

## > Search the gap under the drawer.
Claire's fingers find something taped beneath the drawer. She peels it loose, and the tape rasps. It is Josie's memory card, and she pockets it. Josie always knew where Claire would look. Her laptop is still out in her truck. The officer turns at the sound. "What have you got there?" His hand is already out. The officer plants himself between her and the front door and holds out a gloved hand. "Whatever you just took from that desk. Let's see it, ma'am. Right now."

`scene=1A turn=9 card_with=player key_evidence_recovered stops=[(None, [])] requests=9`

## > Give the memory card to the officer.
Josie hid this where only Claire would look. If Claire gives it to the officer, she may never learn what it says, and the story will go another way. Continue, or go back?

`scene=1A turn=9 card_with=player key_evidence_recovered stops=[('warning', [])] requests=10`

## > !continue
The officer's gloved hand is already out, and he looks surprised as Claire drops Josie's memory card into it. "People rarely hand things over without a fight," he remarks, turning the card over to check both sides, but there's nothing written on it. Just then, his radio crackles to life, calling him away. "Don't leave," he tells Claire, "I'll be back." With that, he tucks the memory card into his pocket and heads out of the kitchen, leaving Claire alone with her thoughts.

`scene=1A turn=10 card_with=officer key_evidence_recovered card_handed_over patrol_departed stops=[('warning', [])] requests=10`

## > Go out to my truck.
Claire walks from the kitchen to her truck, her eyes fixed on the vehicle as she moves through the quiet morning air. She passes by the house gate and approaches the truck, parked at the curb. Frank, the elderly neighbor, watches from the fence between the yards, his expression tired and uncertain. Claire's laptop sits on the center console, within reach of the driver's seat, where she is now headed. Other patrols are checking parked vehicles down the block. Claire gets into the driver's seat of her truck. Claire's laptop sits on the center console.

`scene=1A turn=11 card_with=officer key_evidence_recovered card_handed_over patrol_departed stops=[(None, [])] requests=11`

## > Start the laptop.
Claire reaches for her laptop on the center console and opens it, the screen flickering to life as she waits for it to boot up.

`scene=1A turn=12 card_with=officer key_evidence_recovered card_handed_over patrol_departed stops=[(None, [])] requests=12`

## > Search the truck for a spare drive.
Claire scans the truck, searching for a spare drive. Her eyes land on the center console, where her laptop sits open, and then move to the glove compartment and under the seats. She checks the back of the passenger seat and the floor of the truck, but doesn't see a spare drive. She notices a small storage compartment under the driver's seat, slightly ajar, which she hadn't noticed before. Down the street, the patrol car that left is turning back toward Josie's house.

`scene=1A turn=13 card_with=officer key_evidence_recovered card_handed_over patrol_departed stops=[(None, [])] requests=13`

## > Watch the street.
Claire watches the street, her eyes following the patrol car as it turns back toward Josie's house. The morning air is quiet, with only the sound of sirens carrying from the next street. Frank, the elderly neighbor, stands at the fence between the yards, his eyes fixed on Claire's truck. The officer in the passenger seat remains silent, his gloved hand still held out, waiting for Claire to hand over whatever she took from the desk. The patrol car that left pulls up beside Claire's truck. The officer climbs into the passenger seat and holds out Josie's memory card.

`scene=1A turn=14 card_with=player key_evidence_recovered card_handed_over card_returned_1a patrol_departed stops=[(None, [])] requests=14`

## > Read the card on my laptop.
Claire carefully inserts Josie's memory card into her laptop, trying not to draw the officer's attention. The officer, still waiting for her to hand over the memory card, eyes her suspiciously. As the laptop reads the card, a woman's voice says "Claire". The screen displays folders labeled "Larkin Hall", "Thursday meatloaf", and "Shower soprano". Claire's eyes widen as she recognizes the references to her college days with Josie. "This is a message from Josie," she says, "from our time in college. Larkin Hall was our dorm, and we always complained about the Thursday meatloaf in the cafeteria. Our roommate used to sing in the shower." The officer raises an eyebrow, but Claire continues, "Josie chose these folder names because they're a message only I would recognize." As she navigates the files, Josie's voice comes through the laptop's speakers, saying "Claire, do not trust the emergency broadcasts." The recording ends abruptly with the sound of a door opening behind Josie. Claire's eyes scan the files, finding references to the Continuity Initiative and a plan to choose who remains. She also finds a note about a park bench, which appears to be Josie's dead drop. The officer, who introduces himself as Delgado, looks at her with a mixture of curiosity and suspicion. Claire heads for the park by the back streets, avoiding checkpoints and emergency patrols. The park is quiet enough for Claire to hear the loudspeaker clearly. A bicycle stands on its kickstand. At the fence, an empty leash pulls tight in the wind. The bench where Josie met her source is just off the service path. Across the path a man looks up when Claire stops at it. There is nobody else left for him to be watching.

`scene=1B turn=15 card_with=None key_evidence_recovered card_handed_over card_returned_1a officer_name_known federal_program_known patrol_departed stops=[(None, [])] requests=15`

## > Ask the officer what is on his list.
Claire approaches the passenger side of her truck and asks Officer Delgado what is on his list. He looks up, seemingly hesitant to share the information, and glances at the printed list in his hand.

`scene=1B turn=16 card_with=None key_evidence_recovered card_handed_over card_returned_1a officer_name_known federal_program_known patrol_departed stops=[(None, [])] requests=16`

## > Drive to the park.
Claire is already in the park, standing near her truck, with the damaged park surroundings and the ordinary bench in sight. The man watching her is still present, and the checkpoints and emergency patrols add to the sense of exposure. Claire's truck is parked, and Officer Delgado is in the passenger seat.

`scene=1B turn=17 card_with=None key_evidence_recovered card_handed_over card_returned_1a officer_name_known federal_program_known patrol_departed stops=[(None, [])] requests=17`

## > Search under the bench.
Claire reaches under the bench and comes up with a transit token, a handwritten number sequence and Josie's photograph. Three square notches bite into the token's edge. On the paper, a pencil rubbing of that edge sits beside a row of numbers. Below it, Josie has underlined C-118-07 twice. Claire pockets all three. Across the path the man takes one step toward the bench and stops.

`scene=1B turn=18 card_with=None key_evidence_recovered card_handed_over card_returned_1a officer_name_known federal_program_known patrol_departed stops=[(None, [])] requests=18`

{'requests': 18, 'chars_in': 145978, 'chars_out': 10537} estimated $0.0166