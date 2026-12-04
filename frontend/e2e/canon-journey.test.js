import assert from "node:assert/strict";
import test from "node:test";

import * as journey from "./canon-journey.js";
import { storyText } from "./story-view.js";

const expectedOneA = [
  "Search the kitchen and the back door for concrete signs of what happened here - the overturned chair, the forced lock, her phone left on the floor.",
  "Search under the drawer in her workstation.",
  storyText("Read the remaining research fragments on $friend.first's $key_evidence.noun."),
  "Go outside.",
  storyText("Go out to $player.first's truck."),
  storyText("Read the files on $friend.first's $key_evidence.noun."),
  storyText("Play the damaged recording on $friend.first's $key_evidence.noun."),
  storyText("Watch the officers ask about $friend.first's research."),
];

const expectedThreeC = [
  "Send the evidence package.",
  storyText("Copy $executive.first's archive."),
  "Restore the drainage pumps.",
  "Open the surface gates.",
  "Check reports from other detention sites.",
  "Call the families of the missing.",
  "Open the recovered document.",
];

test("keeps the canon journey scene prompts available and scene-aware", () => {
  assert.deepEqual(journey.scenePrompts["1A"], expectedOneA);
  assert.deepEqual(journey.scenePrompts["3C"], expectedThreeC);
  assert.equal(journey.promptFor("1A", expectedOneA.length), expectedOneA[0]);
  assert.ok(journey.scenePrompts["1A"].some((prompt) => prompt.includes("Read") && prompt.includes(storyText("$key_evidence.noun"))));
  for (const sceneId of ["1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C"]) {
    assert.ok(journey.scenePrompts[sceneId]?.length, `${sceneId} needs at least one prompt`);
  }
  assert.equal("spineJourney" in journey, false);
});
