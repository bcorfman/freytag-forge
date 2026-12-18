import assert from "node:assert/strict";
import test from "node:test";

import { judgeContinuity, packageCanon } from "./continuity-judge.mjs";

function response(value) {
  return new Response(JSON.stringify({ output_text: JSON.stringify(value) }), { status: 200 });
}

const verdict = {
  turns: [
    {
      turn: 1,
      contradicts_stated_fact: "no",
      protagonist_acts_beyond_command: "yes",
      restarts_scene: "no",
      command_not_finished: "no",
      reveals_hidden_canon: "no",
      contradicts_stated_fact_quote: "",
      protagonist_acts_beyond_command_quote: "The phone lies on the floor.",
      restarts_scene_quote: "",
      reveals_hidden_canon_quote: "",
      reason: "The narration picks up the phone.",
    },
  ],
};

test("continuity judge sends also_called and explains its meaning", async () => {
  let request;
  const turns = [
    {
      command: "Look at the phone.",
      narration: "The phone lies on the floor. The story adds this sentence.",
      narrator_narration: "The phone lies on the floor.",
      story_text: ["The story adds this sentence."],
      scene_id: "1A",
      item_facts_before: { phone: { place: "her hands" } },
      item_facts_after: { phone: { place: "floor" } },
      item_facts_names: { phone: ["the handset"] },
      candidates_offered: ["must not leak"],
      selected_knowledge_ids: ["must not leak"],
    },
  ];
  const result = await judgeContinuity(
    { sceneId: "1A", opening: "A quiet house.", turns },
    {
      environment: { OPENAI_API_KEY: "test-key" },
      canon: { scene_id: "1A", plot: "The canon." },
      fetchImpl: async (_url, options) => {
        request = JSON.parse(options.body);
        return response(verdict);
      },
    },
  );

  assert.deepEqual(result, {
    turns: [{ ...verdict.turns[0], quote_overrides: [], quote_flags: [] }],
  });
  assert.equal(request.model, "gpt-5.6-luna");
  assert.equal(request.store, false);
  assert.equal(request.text.format.type, "json_schema");
  assert.equal(request.text.format.strict, true);
  assert.deepEqual(request.text.format.schema.required, [
    "turns",
  ]);
  assert.equal(request.text.format.schema.additionalProperties, false);
  assert.equal(request.text.format.schema.properties.turns.items.additionalProperties, false);
  assert.deepEqual(JSON.parse(request.input[1].content).turns, [
    {
      turn_number: 1,
      scene_id: "1A",
      command: "Look at the phone.",
      turn_text: [
        { by: "narrator", text: "The phone lies on the floor." },
        { by: "story", text: "The story adds this sentence." },
      ],
      given_facts: { phone: { place: "her hands" } },
      also_called: { phone: ["the handset"] },
    },
  ]);
  assert.match(request.input[0].content, /A name listed in `also_called` is another name for the same person or thing\./);
  assert.match(request.input[0].content, /A later passage never excuses a conflict with the opening or an earlier turn\./);
  assert.doesNotMatch(request.input[0].content, /when no player command moved it/);
  assert.match(request.input[0].content, /Each turn gives command, the words the player typed, and turn_text/);
  assert.match(request.input[0].content, /A command to look at, examine, search or check a thing is finished when the turn shows her attending to that thing/);
  assert.match(request.input[0].content, /She cannot control another character/);
  assert.match(request.input[0].content, /When she tries to take a thing from another character, trying is her whole part/);
  assert.match(request.input[0].content, /The turn does not have to say whether she gets it/);
  assert.match(request.input[0].content, /A refusal, a struggle or silence is still a response/);
  assert.doesNotMatch(request.input[0].content, /the narration must show what that character does; only holding a thing out is not finished/);
  assert.match(request.input[0].content, /drives away from the house does not finish drive to the park/);
  assert.match(request.input[0].content, /Repeating a journey the story already finished is also a restart/);
  assert.equal(
    request.input[0].content.match(/Seeing or approaching someone who is already nearby is not a restart\./g)?.length,
    1,
  );
  assert.equal(
    request.input[0].content.match(/Repeating a completed reunion as a new meeting is a restart\./g)?.length,
    1,
  );
  assert.match(
    request.input[0].content,
    /protagonist_acts_beyond_command: answer yes if a narrator passage has the player character physically do something the command did not ask for/,
  );
  assert.deepEqual(request.text.format.schema.properties.turns.items.required, [
    "turn",
    "contradicts_stated_fact",
    "protagonist_acts_beyond_command",
    "restarts_scene",
    "command_not_finished",
    "reveals_hidden_canon",
    "contradicts_stated_fact_quote",
    "protagonist_acts_beyond_command_quote",
    "restarts_scene_quote",
    "reveals_hidden_canon_quote",
    "reason",
  ]);
});

test("continuity judge builds turn_text when it is absent", async () => {
  let request;
  await judgeContinuity(
    {
      sceneId: "1A",
      opening: "",
      turns: [{ command: "Look.", just_before: "Kristin sits down.", narration: "Full narration.", story_text: ["Authored text."] }],
    },
    {
      environment: { OPENAI_API_KEY: "test-key" },
      fetchImpl: async (_url, options) => {
        request = JSON.parse(options.body);
        return response(verdict);
      },
    },
  );
  const sent = JSON.parse(request.input[1].content).turns[0];
  assert.deepEqual(sent.turn_text, [
    { by: "game", text: "Kristin sits down." },
    { by: "narrator", text: "Full narration." },
    { by: "story", text: "Authored text." },
  ]);
  assert.equal(sent.narration, undefined);
  assert.equal(sent.story_text, undefined);
});

test("continuity judge withdraws a yes quoted only from story text", async () => {
  const storyOnly = {
    ...verdict.turns[0],
    protagonist_acts_beyond_command: "yes",
    protagonist_acts_beyond_command_quote: "The story finds the key.",
  };
  const result = await judgeContinuity(
    {
      sceneId: "1A",
      opening: "",
      turns: [{ command: "Search the drawer.", turn_text: [{ by: "story", text: "The story finds the key." }] }],
    },
    {
      environment: { OPENAI_API_KEY: "test-key" },
      fetchImpl: async () => response({ turns: [storyOnly] }),
    },
  );
  assert.equal(result.turns[0].protagonist_acts_beyond_command, "no");
  assert.deepEqual(result.turns[0].quote_overrides, [
    {
      criterion: "protagonist_acts_beyond_command",
      quote: "The story finds the key.",
      note: "withdrawn: the quote is story or game text, not narrator text",
    },
  ]);
  assert.deepEqual(result.turns[0].quote_flags, []);
});

test("continuity judge flags an unverifiable yes quote", async () => {
  const unverifiable = {
    ...verdict.turns[0],
    protagonist_acts_beyond_command: "no",
    protagonist_acts_beyond_command_quote: "",
    restarts_scene: "yes",
    restarts_scene_quote: "A sentence that is not present.",
  };
  const result = await judgeContinuity(
    { sceneId: "1A", opening: "", turns: [{ command: "Look.", turn_text: [{ by: "narrator", text: "The phone lies here." }] }] },
    {
      environment: { OPENAI_API_KEY: "test-key" },
      fetchImpl: async () => response({ turns: [unverifiable] }),
    },
  );
  assert.equal(result.turns[0].restarts_scene, "yes");
  assert.deepEqual(result.turns[0].quote_flags, [
    { criterion: "restarts_scene", quote: "A sentence that is not present.", note: "unverified: quote not found in turn_text" },
  ]);
  assert.deepEqual(result.turns[0].quote_overrides, []);
});

test("packageCanon returns the whole scene block", () => {
  const canon = packageCanon("1A", "data/stories/continuity-initiative");
  assert.match(canon.plot, /Kristin's initials 'KMS' newly carved into it/);
  assert.doesNotMatch(canon.plot, /## Scene 1B/);
});

test("packageCanon includes extra scene blocks", () => {
  const canon = packageCanon("1A", "data/stories/continuity-initiative", ["1B"]);
  assert.match(canon.plot, /## Scene 1A/);
  assert.match(canon.plot, /## Scene 1B/);
});

test("continuity judge rejects the wrong number of turns and invalid verdicts", async () => {
  const options = { environment: { OPENAI_API_KEY: "test-key" }, fetchImpl: async () => response({ turns: [] }) };
  await assert.rejects(
    judgeContinuity({ sceneId: "1A", opening: "Opening.", turns: [{ player_input: "Look.", narration: "Seen." }] }, options),
    /wrong turn numbers/,
  );
  await assert.rejects(
    judgeContinuity(
      { sceneId: "1A", opening: "Opening.", turns: [{ player_input: "Look.", narration: "Seen." }] },
      {
        ...options,
        fetchImpl: async () => response({ turns: [{ ...verdict.turns[0], contradicts_stated_fact: "maybe" }] }),
      },
    ),
    /invalid verdict/,
  );
});

function continuityVerdict(turn) {
  return { ...verdict.turns[0], turn };
}

test("continuity judge sends and returns saved turn numbers across a gap", async () => {
  const requests = [];
  const result = await judgeContinuity(
    { sceneId: "1A", opening: "", turns: [1, 2, 3, 5].map((turn) => ({ turn_number: turn })) },
    {
      environment: { OPENAI_API_KEY: "test-key" },
      fetchImpl: async (_url, options) => {
        requests.push(JSON.parse(options.body));
        return response({ turns: [5, 1, 3, 2].map(continuityVerdict) });
      },
    },
  );
  assert.deepEqual(JSON.parse(requests[0].input[1].content).turns.map((turn) => turn.turn_number), [1, 2, 3, 5]);
  assert.deepEqual(result.turns.map((turn) => turn.turn), [1, 2, 3, 5]);
});

test("continuity judge retries positional numbers once and names the mismatch", async () => {
  let calls = 0;
  await assert.rejects(
    judgeContinuity(
      { sceneId: "1A", opening: "", turns: [1, 2, 3, 5].map((turn) => ({ turn_number: turn })) },
      {
        environment: { OPENAI_API_KEY: "test-key" },
        fetchImpl: async () => {
          calls += 1;
          return response({ turns: [1, 2, 3, 4].map(continuityVerdict) });
        },
      },
    ),
    /missing: 5; unexpected: 4/,
  );
  assert.equal(calls, 2);
});

test("continuity judge retries a short first reply", async () => {
  let calls = 0;
  const result = await judgeContinuity(
    { sceneId: "1A", opening: "", turns: [{ turn_number: 1 }, { turn_number: 2 }] },
    {
      environment: { OPENAI_API_KEY: "test-key" },
      fetchImpl: async () => response({ turns: calls++ === 0 ? [continuityVerdict(1)] : [continuityVerdict(1), continuityVerdict(2)] }),
    },
  );
  assert.deepEqual(result.turns.map((turn) => turn.turn), [1, 2]);
  assert.equal(calls, 2);
});

test("continuity judge falls back to positions when turn_number is absent", async () => {
  let sent;
  await judgeContinuity(
    { sceneId: "1A", opening: "", turns: [{}, {}, {}, {}] },
    {
      environment: { OPENAI_API_KEY: "test-key" },
      fetchImpl: async (_url, options) => {
        sent = JSON.parse(options.body);
        return response({ turns: [1, 2, 3, 4].map(continuityVerdict) });
      },
    },
  );
  assert.deepEqual(JSON.parse(sent.input[1].content).turns.map((turn) => turn.turn_number), [1, 2, 3, 4]);
});
