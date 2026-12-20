import { storyText } from "./story-view.js";

// Prompts are grouped by scene, not by turn number. The narration model may
// legitimately satisfy a scene's outgoing bridge in fewer turns than the
// authored maximum, so a fixed turn-indexed script produces false failures the
// moment a valid faster ordering is chosen. The harness reads the scene the
// runtime reports and sends that scene's next prompt.
//
// Each scene's prompts follow its authored beat order in plot.md, one beat per
// prompt. A prompt must never presuppose a beat that has not happened yet: the
// canon judge reads a player action that already knows a later reveal as the
// scene contradicting its own authored order. Asking to watch "the marked gate"
// on the first turn of 1A failed exactly that way, because the patrol has not
// visited and marked it until 1A.4.
export const scenePrompts = {
  // Recover the card, hear the warning, then time the broadcast from the truck.
  "1A": [
    "Search the kitchen for signs of a struggle.",
    "Search under the drawer in her workstation.",
    "Go outside.",
    "Get into my truck.",
    storyText("Read the files on $friend.first's $key_evidence.noun."),
    storyText("Play the damaged recording on $friend.first's $key_evidence.noun."),
    "Listen to two passes of the emergency broadcast on the truck radio.",
    "Watch the patrol from my truck.",
  ],
  // 1B.1 dead drop -> 1B.2 the man following -> 1B.3 his warning -> 1B.4 ambush and escape
  "1B": [
    "Search under the park bench.",
    "Read the handwritten number sequence.",
    "Examine the photograph from under the bench.",
    "Listen to the loudspeaker by the service path.",
    storyText("Show $friend.first's photograph to the man and ask who he is."),
    "Enter the storm drain through the service gate.",
  ],
  // Spot the transfer, check the number, then choose the watch or service entrance.
  "1C": [
    "Inspect the electrical load and fresh ventilation at the loading docks.",
    "Observe the captives on the dock ramp.",
    "Read the handwritten number sequence.",
    "Give my watch to the hooded woman on the ramp.",
    "Listen to the broadcast through the vents.",
    storyText("Follow $theorist.first through the service entrance."),
    "Copy the prisoner numbers from the processing line.",
  ],
  // 2A incident: supervisor at the gate -> inspect the real cooling fault -> diagnose it to the supervisor
  "2A": [
    "Drive to the facility perimeter.",
    "Meet the shift supervisor at the facility gate.",
    "Read the pressure gauge at the cooling manifold.",
    "Diagnose the real cooling-water pressure fault and ventilation problem to the supervisor.",
  ],
  // 2B incident: the player's own file and the record -> the whispered name choice -> the friend's one reply
  "2B": [
    "Pull my file at the archive terminals.",
    storyText("Keep $theorist.first's name in the $author_record.noun."),
    storyText("Type one reply to $friend.first on the medical terminal."),
    "Study the medical terminal's maintenance line again.",
    "Read the held transfers in the transfer queue.",
  ],
  // 2C incident: the executive's offer and the purge order -> commit by acting -> the friend's route widens the options
  "2C": [
    storyText("Tell $executive.first my answer to her offer."),
    storyText("Transmit the copied $secret_system files from the broadcast uplink."),
    "Free the prisoners on the transfer carts.",
  ],
  // 3A.1 reach the friend -> 3A.2 experiments -> 3A.3 override codes -> 3A.4 uprising
  "3A": [
    storyText("Find $friend.first in the detention sector."),
    "Go to the medical level.",
    "Read the experiment records.",
    "Ask the imprisoned official for the emergency gate authorization.",
    "Signal the prisoners to start the uprising at the checkpoints.",
  ],
  // 3B.1 overload the system -> 3B.2 the executive's office -> 3B.3 betrayal -> 3B.4 relay
  "3B": [
    "Set off false alarms across the infrastructure.",
    storyText("Confront $executive.first about the experiments in her office."),
    storyText("Check $antagonist.first's remote channel on the executive screen."),
    storyText("Ask $executive.first for the detention-site locations."),
    storyText("Tell $theorist.first to send his confession through the relay chamber."),
  ],
  // Send the evidence, preserve the archive and delegate the gates before restoring the pumps.
  "3C": [
    "Send the evidence package.",
    storyText("Copy $executive.first's archive."),
    storyText("Hand the gate authorization to $friend.first."),
    "Restore the drainage pumps.",
    "Check reports from other detention sites.",
    "Call the families of the missing.",
    "Open the recovered document.",
  ],
};

// A scene may need more turns than it has authored prompts - a reveal can be
// gated on a pacing event that only lands later in the scene. Cycling re-offers
// the earlier intents once that gate opens, where clamping to the last prompt
// would strand a beat the scene still needs.
export function promptFor(sceneId, usedCount) {
  const prompts = scenePrompts[sceneId];
  if (!prompts) throw new Error(`No authored prompts for scene ${sceneId}.`);
  return prompts[usedCount % prompts.length];
}
