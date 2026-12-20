import assert from "node:assert/strict";
import test from "node:test";

import * as journey from "./canon-journey.js";
import { storyText } from "./story-view.js";

const expectedOneA = [
  "Search the kitchen for signs of a struggle.",
  "Search under the drawer in her workstation.",
  "Go outside.",
  "Get into my truck.",
  storyText("Read the files on $friend.first's $key_evidence.noun."),
  storyText("Play the damaged recording on $friend.first's $key_evidence.noun."),
  "Listen to two passes of the emergency broadcast on the truck radio.",
  "Watch the patrol from my truck.",
];

const expectedThreeC = [
  "Send the evidence package.",
  storyText("Copy $executive.first's archive."),
  storyText("Hand the gate authorization to $friend.first."),
  "Restore the drainage pumps.",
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
