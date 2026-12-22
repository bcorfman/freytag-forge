import assert from "node:assert/strict";
import test from "node:test";
import { aggregate, aggregateByScene, analyseRun, askPlayer, artifactReport, bundlesCategory, collectBundles, collectPrompts, formatMarkdown, gameBreakPolicy, handleGameBreak, playerModel, playerPrompt, profileInfo, promptsCategory, sceneIdsForRun, turnLog, turnRecord, unseenTerms, validateCommand } from "./blind-player.js";
import { resolveWarningIfPresent } from "./helpers.js";
import { storyText } from "./story-view.js";

const response = (command, usage) => ({ ok: true, status: 200, json: async () => ({ output_text: JSON.stringify({ command }), ...(usage === undefined ? {} : { usage }) }) });
const fakeMap = { scenes: [{ scene_id: "SECRET", location: { name: "Vault" }, gates: [{ sources: [{ id: "SECRET_SOURCE", player_earned: true }] }] }] };

test("player prompt contains only screen data", () => {
  const prompt = playerPrompt({ transcript: "A plain room.", status: "Scene S1 • rising" });
  assert.equal(prompt.system.includes("SECRET"), false);
  assert.equal(JSON.stringify(prompt).includes("Vault"), false);
  assert.equal(JSON.stringify(prompt).includes("SECRET_SOURCE"), false);
  assert.equal(JSON.stringify(fakeMap).includes("SECRET"), true);
});

test("game-break policy defaults, accepts proceed, and rejects unknown values", () => {
  assert.equal(gameBreakPolicy({}), "return");
  assert.equal(gameBreakPolicy({ BLIND_PLAYER_BREAK_POLICY: "proceed" }), "proceed");
  assert.throws(() => gameBreakPolicy({ BLIND_PLAYER_BREAK_POLICY: "sometimes" }), /must be "return" or "proceed"/);
});

function fakeGameBreakPage({ visible = true, reason = "A future dependency is at risk.", clickError = false, hideOnClick = true } = {}) {
  let panelVisible = visible;
  const clicks = [];
  return {
    clicks,
    locator(selector) {
      if (selector === "#game-break-panel") return { isVisible: async () => panelVisible };
      if (selector === "#game-break-reason") return { textContent: async () => reason };
      return {
        click: async () => {
          clicks.push(selector);
          if (clickError) throw new Error("click failed");
          if (hideOnClick) panelVisible = false;
        },
      };
    },
  };
}

test("handles returned, proceeded, and timed-out game breaks", async () => {
  const returnedPage = fakeGameBreakPage();
  assert.deepEqual(await handleGameBreak(returnedPage, { game_break: { warning_id: "w1" }, state: { scene_id: "A", pending_game_break: true } }, { policy: "return", timeoutMs: 10 }), {
    warning_id: "w1", reason: "A future dependency is at risk.", policy: "return", decision: "return_to_scene", outcome: "returned",
    before: { scene_id: "A", pending_game_break: true }, after: null,
  });
  assert.deepEqual(returnedPage.clicks, ["#return-to-scene-button"]);
  const proceededPage = fakeGameBreakPage();
  const proceeded = await handleGameBreak(proceededPage, { game_break: { warning_id: "w2", reason: "Proceed?" }, state: { scene_id: "A", turn_index: 2, pending_game_break: true } }, { policy: "proceed", timeoutMs: 10, nextPayload: { state: { scene_id: "A", turn_index: 3, pending_game_break: false } } });
  assert.equal(proceeded.outcome, "proceeded");
  assert.deepEqual(proceeded.after, { scene_id: "A", turn_index: 3, pending_game_break: false });
  assert.deepEqual(proceededPage.clicks, ["#proceed-button"]);
  const timeoutPage = fakeGameBreakPage({ hideOnClick: false });
  const timeout = await handleGameBreak(timeoutPage, { game_break: { warning_id: "w3", reason: "Stuck." }, state: { scene_id: "A", pending_game_break: true } }, { policy: "return", timeoutMs: 0 });
  assert.equal(timeout.outcome, "timeout");
});

test("resolves warnings and rejects a game-break timeout", async () => {
  assert.equal(await resolveWarningIfPresent(fakeGameBreakPage({ visible: false })), false);
  assert.equal(await resolveWarningIfPresent(fakeGameBreakPage()), true);
  await assert.rejects(
    () => resolveWarningIfPresent(fakeGameBreakPage({ clickError: true })),
    /game-break panel did not close .*warning_id=null.*outcome=timeout/,
  );
});

test("validates player input rules", () => {
  for (const command of ["Search the desk.", "Open my laptop."]) assert.equal(validateCommand(command).ok, true);
  for (const command of ["I search the desk.", "Wait.", "Keep watch.", "Search without touching.", "Search the desk"]) assert.equal(validateCommand(command).ok, false);
});

test("turnRecord carries semantic fallback and prompt metadata", () => {
  const payload = { state: { scene_id: "A" }, segments: [{ grounding_ids: ["desk"] }], delivery: { x: 1 }, semantic_match: { ran: true, matched: "desk" }, prompt: "full prompt", attempt_bundle: { outcome: "committed" }, pacing_replay: { fired_event_ids: ["beat-1"], null_grounding_ids: ["desk"] } };
  assert.deepEqual(turnRecord({ turn: 1, input: "Search the desk.", payload, text: "The desk is here." }), {
    turn: 1, input: "Search the desk.", raw_input: "Search the desk.", profile: "canonical", text: "The desk is here.", clarification: null, question_turn: false, story_complete: false, state: { scene_id: "A" }, grounding_ids: ["desk"], delivery: { x: 1 }, semantic_match: { ran: true, matched: "desk" }, prompt: "full prompt", attempt_bundle: { outcome: "committed", profile: "canonical" }, pacing_replay: { fired_event_ids: ["beat-1"], null_grounding_ids: ["desk"] },
    game_break: null,
  });
  assert.deepEqual(turnRecord({ turn: 2, input: "Search the room.", payload: {}, text: "Nothing." }).pacing_replay, null);
  assert.deepEqual(turnRecord({ turn: 2, input: "Search the room.", payload: {}, text: "Nothing." }).semantic_match, null);
  assert.equal(turnRecord({ turn: 2, input: "Search the room.", payload: {}, text: "Nothing." }).prompt, null);
});

test("turnRecord defaults and records story completion", () => {
  assert.equal(turnRecord({ turn: 1, input: "Search the room.", payload: {}, text: "Nothing." }).story_complete, false);
  assert.equal(turnRecord({ turn: 2, input: "Open the door.", payload: { story_complete: true }, text: "The door opens." }).story_complete, true);
  assert.equal(turnRecord({ turn: 3, input: "Open the door.", payload: { state: { story_complete: true } }, text: "The door opens." }).story_complete, true);
});

test("turnLog records the scene clock from state", () => {
  const result = turnLog([
    { turn: 1, input: "Search the desk.", text: "The desk is here.", state: { scene_id: "A", turn_index: 9, turns_since_scene_entry: 8 } },
    { turn: 2, input: "Search the room.", text: "Nothing changes.", state: { scene_id: "A" } },
  ]);
  assert.equal(result[0].turn_index, 9);
  assert.equal(result[0].turns_since_entry, 8);
  assert.equal(result[1].turn_index, null);
  assert.equal(result[1].turns_since_entry, null);
});

test("turnLog preserves telemetry only when its fields are valid arrays", () => {
  const [present, absent, malformed] = turnLog([
    { turn: 1, state: { fired_pacing_event_ids: ["a"] }, pacing_replay: { fired_event_ids: ["a"], null_grounding_ids: [] } },
    { turn: 2 },
    { turn: 3, state: { fired_pacing_event_ids: ["a", 2] }, pacing_replay: { fired_event_ids: "bad", null_grounding_ids: [] } },
  ]);
  assert.deepEqual(present.pacing_replay, { fired_event_ids: ["a"], null_grounding_ids: [] });
  assert.deepEqual(present.fired_pacing_event_ids, ["a"]);
  assert.equal(absent.pacing_replay, null);
  assert.equal(absent.fired_pacing_event_ids, null);
  assert.equal(malformed.pacing_replay, null);
  assert.equal(malformed.fired_pacing_event_ids, null);
});

test("raw profile accepts natural player commands and rejects only its boundaries", () => {
  for (const command of ["Please open my laptop", "I check the drive", "Listen to the recording", "Open it, but don't send anything yet"]) {
    assert.equal(validateCommand(command, "raw").ok, true);
  }
  assert.equal(validateCommand("", "raw").ok, false);
  assert.equal(validateCommand(Array(45).fill("word").join(" "), "raw").ok, false);
  assert.equal(validateCommand("Open it.\nThen send it.", "raw").ok, false);
});

test("profiles default safely and mark unknown names", () => {
  assert.equal(profileInfo("unknown").profile, "canonical");
  assert.match(profileInfo("unknown").warning, /Unknown/);
  assert.equal(playerPrompt({ profile: "raw" }).system.includes("imperative"), false);
});

test("raw turn records preserve the model text and profile", () => {
  const record = turnRecord({ turn: 1, input: "Please open it", raw_input: " Please open it ", profile: "raw", payload: {}, text: "It opens." });
  assert.equal(record.raw_input, " Please open it ");
  assert.equal(record.input, "Please open it");
  assert.equal(record.profile, "raw");
});

test("collects object and string prompts and skips malformed prompts", () => {
  const objectPrompt = { system: "System prompt", user: "User prompt" };
  assert.deepEqual(collectPrompts([
    { turn: 1, prompt: objectPrompt },
    { turn: 2, prompt: "full prompt" },
    { turn: 3, prompt: null },
    { turn: 4, prompt: "   " },
    { turn: 5, prompt: { system: "System prompt" } },
    { turn: 6, prompt: ["system", "user"] },
  ]), [
    { turn: 1, prompt: objectPrompt },
    { turn: 2, prompt: "full prompt" },
  ]);
});

test("collects committed and rejected attempt bundles", () => {
  const bundle = { outcome: "committed" };
  assert.deepEqual(collectBundles([
    { turn: 1, attempt_bundle: bundle },
    { turn: 2, rejected: true, attempt_bundle: { outcome: "rejected" } },
    { turn: 3, attempt_bundle: null },
  ]), [
    { turn: 1, attempt_bundle: bundle },
    { turn: 2, attempt_bundle: { outcome: "rejected" } },
  ]);
});

test("maps prompt report categories", () => {
  assert.equal(promptsCategory("blind-player-r2"), "blind-player-prompts-r2");
  assert.equal(promptsCategory("blind-player"), "blind-player-prompts");
});

test("maps bundle report categories", () => {
  assert.equal(bundlesCategory("blind-player-r2"), "blind-player-bundles-r2");
  assert.equal(bundlesCategory("blind-player"), "blind-player-bundles");
});

test("turnLog emits the contract without prompt, delivery, or state", () => {
  const normal = { turn: 1, input: "Search the desk.", text: "The desk is here.", state: { scene_id: "A", fired_pacing_event_ids: ["beat-1"] }, pacing_replay: { fired_event_ids: ["beat-1"], null_grounding_ids: [] }, grounding_ids: ["desk"], delivery: { hidden: true }, semantic_match: { ran: true, matched: "desk" }, prompt: "secret prompt", attempt_bundle: { transition_cause: "earned", outcome: "committed" } };
  const rejectedTurn = { turn: 2, input: "Search the room.", text: "", rejected: true, rejection: "bad response", state: null, grounding_ids: [], delivery: {}, semantic_match: null, prompt: "another secret", attempt_bundle: { transition_cause: "none", outcome: "rejected" } };
  const withoutMatch = { turn: 3, input: "Open the door.", text: "The door opens.", state: { scene_id: "B" }, grounding_ids: ["door"], semantic_match: undefined };
  const result = turnLog([normal, rejectedTurn, withoutMatch]);
  assert.deepEqual(result, [
    { turn: 1, input: "Search the desk.", raw_input: "Search the desk.", profile: "canonical", text: "The desk is here.", rejected: false, story_complete: false, rejection: null, scene_id: "A", turn_index: null, turns_since_entry: null, pacing_replay: { fired_event_ids: ["beat-1"], null_grounding_ids: [] }, fired_pacing_event_ids: ["beat-1"], semantic_match: { ran: true, matched: "desk" }, grounding_ids: ["desk"], candidates_offered: [], matched_candidate: null, transition_cause: "earned", outcome: "committed", game_break: null },
    { turn: 2, input: "Search the room.", raw_input: "Search the room.", profile: "canonical", text: "", rejected: true, story_complete: false, rejection: "bad response", scene_id: null, turn_index: null, turns_since_entry: null, pacing_replay: null, fired_pacing_event_ids: null, semantic_match: null, grounding_ids: [], candidates_offered: [], matched_candidate: null, transition_cause: "none", outcome: "rejected", game_break: null },
    { turn: 3, input: "Open the door.", raw_input: "Open the door.", profile: "canonical", text: "The door opens.", rejected: false, story_complete: false, rejection: null, scene_id: "B", turn_index: null, turns_since_entry: null, pacing_replay: null, fired_pacing_event_ids: null, semantic_match: null, grounding_ids: ["door"], candidates_offered: [], matched_candidate: null, transition_cause: null, outcome: null, game_break: null },
  ]);
  for (const entry of result) assert.deepEqual(Object.keys(entry).sort(), ["candidates_offered", "fired_pacing_event_ids", "game_break", "grounding_ids", "input", "matched_candidate", "outcome", "pacing_replay", "profile", "raw_input", "rejected", "rejection", "scene_id", "semantic_match", "story_complete", "text", "transition_cause", "turn", "turn_index", "turns_since_entry"]);
  assert.equal(JSON.stringify(result).includes("prompt"), false);
});

test("turnLog records reveal candidates defensively", () => {
  const logged = turnLog([
    { turn: 1, attempt_bundle: { reveal_selection: { shortlist_ids: ["a", "b"], matched: null } } },
    { turn: 2, attempt_bundle: { reveal_selection: { shortlist_ids: ["a", "b"], matched: "b" } } },
    { turn: 3, attempt_bundle: { reveal_selection: { shortlist_ids: ["a", "b"], matched: "c" } } },
    { turn: 4, attempt_bundle: { reveal_selection: { matched: "k" } } },
    { turn: 5, rejected: true },
    { turn: 6, attempt_bundle: { reveal_selection: { shortlist_ids: "a", matched: "k" } } },
    { turn: 7, attempt_bundle: { reveal_selection: { shortlist_ids: [1, 2], matched: "k" } } },
    { turn: 8, attempt_bundle: { reveal_selection: { shortlist_ids: null, matched: "k" } } },
  ]);
  assert.deepEqual(logged.map(({ candidates_offered, matched_candidate }) => ({ candidates_offered, matched_candidate })), [
    { candidates_offered: ["a", "b"], matched_candidate: null },
    { candidates_offered: ["a", "b"], matched_candidate: "b" },
    { candidates_offered: ["a", "b", "c"], matched_candidate: "c" },
    { candidates_offered: ["k"], matched_candidate: "k" },
    { candidates_offered: [], matched_candidate: null },
    { candidates_offered: ["k"], matched_candidate: "k" },
    { candidates_offered: ["k"], matched_candidate: "k" },
    { candidates_offered: ["k"], matched_candidate: "k" },
  ]);
});

test("records clarification turns without treating them as rejected story commands", () => {
  const clarification = { original_command: "Open the terminal.", noun: "terminal", options: [{ id: "archive", name: "archive terminals" }], round: 1 };
  const question = turnRecord({ turn: 1, input: "Open the terminal.", payload: { clarification, state: { scene_id: "A" } }, text: "Do you mean the archive terminals?" });
  assert.deepEqual(question.clarification, clarification);
  assert.equal(question.question_turn, true);

  const logged = turnLog([{ ...question, rejected: true, rejection: "should not count" }]);
  assert.deepEqual(logged[0].clarification, clarification);
  assert.equal(logged[0].question_turn, true);
  assert.equal(logged[0].rejected, false);
  const result = analyseRun({ sceneEntry: scene, turns: [question, committed(2, "B")] });
  assert.equal(result.turn_count, 1);
  assert.equal(result.rejected_count, 0);
  assert.equal(result.transition_turn, 2);
});

test("askPlayer handles key, cap, retry, and invalid responses", async () => {
  await assert.rejects(() => askPlayer({ transcript: "", status: "", environment: {}, fetchImpl: async () => response("Search the desk.") }), /OPENAI_API_KEY/);
  const counter = { calls: 0 };
  assert.equal(await askPlayer({ transcript: "", status: "", environment: { OPENAI_API_KEY: "x" }, counter, fetchImpl: async () => response("Search the desk.") }), "Search the desk.");
  assert.equal(counter.calls, 1);
  await assert.rejects(() => askPlayer({ transcript: "", status: "", cap: 1, counter, environment: { OPENAI_API_KEY: "x" }, fetchImpl: async () => response("Search the desk.") }), /cap/);
  let calls = 0;
  const retryCounter = { calls: 0 };
  assert.equal(await askPlayer({ transcript: "", status: "", environment: { OPENAI_API_KEY: "x" }, counter: retryCounter, fetchImpl: async () => response(++calls === 1 ? "I search." : "Search the desk.") }), "Search the desk.");
  await assert.rejects(() => askPlayer({ transcript: "", status: "", environment: { OPENAI_API_KEY: "x" }, fetchImpl: async () => response("Wait.") }), /twice/);
});

test("askPlayer accumulates usage across calls and retries", async () => {
  const counter = { calls: 0 };
  let calls = 0;
  const usage = [
    { input_tokens: 100, input_tokens_details: { cached_tokens: 20 }, output_tokens: 7 },
    { input_tokens: 50, input_tokens_details: { cached_tokens: 5 }, output_tokens: 3 },
  ];
  await askPlayer({ environment: { OPENAI_API_KEY: "x" }, counter, fetchImpl: async () => response("Search the desk.", usage[calls++]) });
  await askPlayer({ environment: { OPENAI_API_KEY: "x" }, counter, fetchImpl: async () => response("Open the door.", usage[calls++]) });
  assert.deepEqual(counter, { calls: 2, input_tokens: 150, cached_input_tokens: 25, output_tokens: 10 });

  const retryCounter = { calls: 0 };
  calls = 0;
  assert.equal(await askPlayer({ environment: { OPENAI_API_KEY: "x" }, counter: retryCounter, fetchImpl: async () => response(calls++ === 0 ? "I search." : "Search the desk.", usage[calls - 1]) }), "Search the desk.");
  assert.deepEqual(retryCounter, { calls: 2, input_tokens: 150, cached_input_tokens: 25, output_tokens: 10 });
});

test("askPlayer ignores missing or malformed usage and bills a distinct total counter", async () => {
  const counter = { calls: 0 };
  const totalCounter = { calls: 0 };
  let calls = 0;
  const responses = [
    response("Search the desk."),
    response("Open the door.", { input_tokens: "bad", input_tokens_details: { cached_tokens: Infinity }, output_tokens: -1 }),
    response("Read the note.", { input_tokens: 10, input_tokens_details: { cached_tokens: 2 }, output_tokens: 4 }),
  ];
  for (const expected of ["Search the desk.", "Open the door.", "Read the note."]) {
    assert.equal(await askPlayer({ environment: { OPENAI_API_KEY: "x" }, counter, totalCounter, fetchImpl: async () => responses[calls++] }), expected);
  }
  assert.deepEqual(counter, { calls: 3, input_tokens: 10, cached_input_tokens: 2, output_tokens: 4 });
  assert.deepEqual(totalCounter, { calls: 3, input_tokens: 10, cached_input_tokens: 2, output_tokens: 4 });
});

test("askPlayer does not add usage for a failed HTTP response", async () => {
  const counter = { calls: 0 };
  const totalCounter = { calls: 0 };
  await assert.rejects(() => askPlayer({ environment: { OPENAI_API_KEY: "x" }, counter, totalCounter, fetchImpl: async () => ({ ok: false, status: 503, json: async () => ({ usage: { input_tokens: 99 } }) }) }), /HTTP 503/);
  assert.deepEqual(counter, { calls: 1 });
  assert.deepEqual(totalCounter, { calls: 1 });
});

test("playerModel and artifact reports preserve player usage", () => {
  assert.equal(playerModel({ E2E_PLAYER_MODEL: "test-player" }), "test-player");
  assert.equal(playerModel({}), "gpt-5.6-luna");
  const usage = { model: "test-player", calls: 2, input_tokens: 10, cached_input_tokens: 3, output_tokens: 4 };
  const single = artifactReport({ scene: "1A", replicates: [{ scene: "1A", prompts: [], bundles: [], player_usage: usage }] }, false);
  assert.deepEqual(single.replicates[0].player_usage, usage);
  assert.equal(Object.hasOwn(single.replicates[0], "prompts"), false);
  const all = artifactReport({ scene: "all", replicates: [{ scenes: [{ scene: "1A", prompts: [], bundles: [], player_usage: usage }] }] }, true);
  assert.deepEqual(all.replicates[0].scenes[0].player_usage, usage);
  assert.equal(Object.hasOwn(all.replicates[0].scenes[0], "bundles"), false);
});

const scene = { scene_id: "A", gates: [{ affordances: [{ entity_id: "door", name: "door", terms: ["door"] }], sources: [{ id: "reveal", player_earned: true }] }] };
test("reports play, timer, none, and unknown exit causes", () => {
  const handoffScene = { ...scene, handoff_after_turns: 13 };
  assert.equal(analyseRun({ sceneEntry: handoffScene, turns: [committed(8, "B")] }).exit_cause, "play");
  assert.equal(analyseRun({ sceneEntry: handoffScene, turns: [committed(13, "B")] }).exit_cause, "timer");
  assert.equal(analyseRun({ sceneEntry: handoffScene, turns: [committed(13)] }).exit_cause, "none");
  assert.equal(analyseRun({ sceneEntry: scene, turns: [committed(8, "B")] }).exit_cause, "unknown");
  assert.equal(analyseRun({ sceneEntry: handoffScene, turns: [committed(8, "B")] }).handoff_after_turns, 13);
  assert.equal(analyseRun({ sceneEntry: scene, turns: [committed(8, "B")] }).handoff_after_turns, null);
});

test("analysis marks ending scenes and leaves ordinary exits unchanged", () => {
  const ending = analyseRun({ sceneEntry: scene, turns: [{ ...committed(1), story_complete: true }] });
  assert.equal(ending.ending_reached, true);
  assert.equal(ending.exit_cause, "ending");
  assert.equal(ending.exit_transition_cause, null);
  const ordinary = analyseRun({ sceneEntry: scene, turns: [committed(1)] });
  assert.equal(ordinary.ending_reached, false);
  assert.equal(ordinary.exit_cause, "none");
});

test("uses earned, forced, and timer bundle causes for exits", () => {
  const handoffScene = { ...scene, handoff_after_turns: 3 };
  const earned = analyseRun({ sceneEntry: handoffScene, turns: [{ ...committed(3, "B"), attempt_bundle: { transition_cause: "earned" } }] });
  const forced = analyseRun({ sceneEntry: handoffScene, turns: [{ ...committed(1, "B"), attempt_bundle: { transition_cause: "forced" } }] });
  const timer = analyseRun({ sceneEntry: handoffScene, turns: [{ ...committed(1, "B"), attempt_bundle: { transition_cause: "timer" } }] });
  assert.equal(earned.exit_cause, "play");
  assert.equal(earned.exit_transition_cause, "earned");
  assert.equal(forced.exit_cause, "forced");
  assert.equal(forced.exit_transition_cause, "forced");
  assert.equal(timer.exit_cause, "timer");
  assert.equal(timer.exit_transition_cause, "timer");
});

test("counts rejected turns with attempt bundles", () => {
  const result = analyseRun({ sceneEntry: scene, turns: [{ ...rejected(1), attempt_bundle: { outcome: "rejected" } }, rejected(2)] });
  assert.equal(result.bundle_rejected_turns, 1);
});

test("aggregates play and timer exit rates", () => {
  const handoffScene = { ...scene, handoff_after_turns: 13 };
  const runs = [
    analyseRun({ sceneEntry: handoffScene, turns: [committed(8, "B")] }),
    analyseRun({ sceneEntry: handoffScene, turns: [committed(13, "B")] }),
    analyseRun({ sceneEntry: handoffScene, turns: [committed(13)] }),
  ];
  assert.equal(aggregate(runs).play_exit_rate, 1 / 3);
  assert.equal(aggregate(runs).timer_exit_rate, 1 / 3);
  assert.equal(aggregate([...runs, { exit_cause: "forced" }]).forced_exit_rate, 1 / 4);
  assert.match(formatMarkdown({ replicates: [{ exit_cause: "forced" }], aggregate: { forced_exit_rate: 1 } }), /Forced exit rate: 1/);
});

test("counts game-break outcomes separately without creating stuck turns", () => {
  const runs = ["returned", "proceeded", "timeout"].map((outcome, index) => analyseRun({
    sceneEntry: scene,
    turns: [{ ...committed(index + 1), game_break: { warning_id: `w${index}`, reason: "reason", policy: "return", decision: outcome === "proceeded" ? "proceed" : "return_to_scene", outcome } }],
  }));
  for (const run of runs) {
    assert.equal(run.game_break_count, 1);
    assert.equal(run.stuck_turns.length, 0);
    assert.equal(run.stuck_runs.length, 0);
  }
  const summary = aggregate(runs);
  assert.equal(summary.game_break_count, 3);
  assert.equal(summary.game_break_returned_count, 1);
  assert.equal(summary.game_break_proceeded_count, 1);
  assert.equal(summary.game_break_timeout_count, 1);
  assert.equal(summary.game_break_rate, 1);
  assert.equal(summary.stuck_run_count, 0);
  assert.equal(summary.rejected_count, 0);
});

test("aggregates all-mode runs by scene", () => {
  const runs = aggregateByScene([
    { scenes: [{ scene: "1A", transition_fired: true, exit_cause: "play" }, { scene: "1B", transition_fired: true, exit_cause: "timer" }] },
    { scenes: [{ scene: "1A", transition_fired: false, exit_cause: "none" }] },
  ]);
  assert.equal(runs["1A"].replicates, 2);
  assert.equal(runs["1A"].play_exit_rate, 0.5);
  assert.equal(runs["1B"].timer_exit_rate, 1);
});

test("validates the optional all-mode scene prefix", () => {
  assert.deepEqual(sceneIdsForRun(["1A", "1B", "1C"], "1A,1B"), ["1A", "1B"]);
  assert.deepEqual(sceneIdsForRun(["1A", "1B"], "all"), ["1A", "1B"]);
  assert.throws(() => sceneIdsForRun(["1A", "1B"], "1B"), /prefix/);
  assert.throws(() => sceneIdsForRun(["1A", "1B"], "1A,NOPE"), /scene ids/);
});

test("analyses stuck runs, silent and clean transitions, and L3", () => {
  const turns = [1, 2, 3].map((turn) => ({ turn, input: "Search the floor.", text: "Nothing changes.", state: { scene_id: "A", fired_storylet_ids: [], fired_pacing_event_ids: [] }, grounding_ids: [], delivery: { must_convey_misses: [] } }));
  const stuck = analyseRun({ sceneEntry: scene, nextSceneEntry: { entry_text: "New room." }, turns, firstStep: scene.gates[0].affordances, later: [] });
  assert.equal(stuck.stuck_runs.length, 1);
  const cleanTurns = [{ turn: 1, input: "Open the door.", text: "The door opens. New room.", state: { scene_id: "B", fired_storylet_ids: ["reveal"], fired_pacing_event_ids: [] }, grounding_ids: ["door"], delivery: { must_convey_misses: [] } }];
  const clean = analyseRun({ sceneEntry: scene, nextSceneEntry: { entry_text: "New room." }, turns: cleanTurns, firstStep: scene.gates[0].affordances, later: [] });
  assert.equal(clean.transition_fired, true);
  assert.equal(clean.silent_transition, false);
  assert.equal(clean.l3.transition.no_skip_or_restart, true);
  assert.equal(aggregate([stuck, clean]).transition_rate, 0.5);
});

const committed = (turn, scene_id = "A", text = "Nothing changes.") => ({
  turn,
  input: "Search the floor.",
  text,
  state: { scene_id, fired_storylet_ids: [], fired_pacing_event_ids: [] },
  grounding_ids: [],
  delivery: { must_convey_misses: [] },
});
const rejected = (turn, rejection = "narration mentions an unavailable entity photo") => ({
  turn,
  input: "Search the floor.",
  rejected: true,
  rejection,
  text: "",
  state: null,
  grounding_ids: [],
  delivery: {},
});

test("rejected turns in the middle are reported and do not become stuck or affect state deltas", () => {
  const result = analyseRun({
    sceneEntry: scene,
    nextSceneEntry: { entry_text: "New room." },
    turns: [committed(1), rejected(2), committed(3)],
    firstStep: scene.gates[0].affordances,
  });
  assert.deepEqual(result.rejected_turns, [{ turn: 2, input: "Search the floor.", rejection: "narration mentions an unavailable entity photo" }]);
  assert.equal(result.rejected_count, 1);
  assert.deepEqual(result.stuck_turns, [1, 3]);
  assert.equal(result.transition_fired, false);
});

test("a rejection right before transition does not hide the transition or affordance", () => {
  const result = analyseRun({
    sceneEntry: scene,
    nextSceneEntry: { entry_text: "New room." },
    turns: [committed(1, "A", "The door is here."), rejected(2), { ...committed(3, "B", "The door opens. New room."), input: "Open the door." }],
    firstStep: scene.gates[0].affordances,
  });
  assert.equal(result.transition_fired, true);
  assert.equal(result.transition_turn, 3);
  assert.equal(result.affordances[0].first_shown_turn, 1);
  assert.equal(result.l3.transition.final_segment_matches_entry, true);
});

test("three consecutive rejections are retained and a stopped run is marked", () => {
  const result = analyseRun({
    sceneEntry: scene,
    nextSceneEntry: { entry_text: "New room." },
    turns: [rejected(1), rejected(2), rejected(3)],
    firstStep: scene.gates[0].affordances,
    stopped_on_rejections: true,
  });
  assert.equal(result.rejected_count, 3);
  assert.equal(result.rejected_turns.length, 3);
  assert.equal(result.stopped_on_rejections, true);
  assert.deepEqual(result.stuck_turns, []);
  assert.equal(result.transition_fired, false);
});

test("aggregate and Markdown report rejected turns", () => {
  const withRejection = { ...analyseRun({ sceneEntry: scene, turns: [committed(1), rejected(2)] }), turn_count: 2, stopped_on_rejections: true };
  const withoutRejection = { ...analyseRun({ sceneEntry: scene, turns: [committed(1)] }), turn_count: 1, stopped_on_rejections: false };
  const summary = aggregate([withRejection, withoutRejection]);
  assert.equal(summary.rejected_count, 1);
  assert.equal(summary.rejected_turn_rate, 1 / 3);
  assert.equal(summary.stopped_on_rejections_count, 1);
  const markdown = formatMarkdown({ replicates: [withRejection, withoutRejection], aggregate: summary });
  assert.match(markdown, /Rejected turns: 1/);
  assert.match(markdown, /narration mentions an unavailable entity photo/);
  assert.match(markdown, /Semantic reveal fallback/);
  assert.match(markdown, /did not return it/);
});

test("Markdown lists and truncates per-turn text", () => {
  const longText = "x".repeat(250);
  const markdown = formatMarkdown({ replicates: [{ replicate: 1, turns: [{ turn: 1, input: "Search the desk.", text: `first\n${longText}` }] }] });
  assert.match(markdown, /## Turns — replicate 1/);
  const line = markdown.split("\n").find((value) => value.startsWith("- t1 "));
  assert.equal(line.length, "- t1 Search the desk. -> ".length + 200);
  assert.equal(line.endsWith("x"), true);
  assert.equal(markdown.includes("first\n"), false);
});

test("analyseRun reports semantic fallback matches only when returned", () => {
  const result = analyseRun({ sceneEntry: scene, turns: [
    { ...committed(1), semantic_match: { ran: true, matched: "door" } },
    { ...committed(2), semantic_match: { ran: true, matched: null } },
    committed(3),
  ] });
  assert.deepEqual(result.semantic_matches, [
    { turn: 1, input: "Search the floor.", ran: true, matched: "door" },
    { turn: 2, input: "Search the floor.", ran: true, matched: null },
  ]);
});

test("opening affordances use turn 0 and the turn 0/1 deadline", () => {
  const affordance = { entity_id: "drawer", name: "drawer", terms: ["drawer"] };
  const entry = { scene_id: "A", gates: [{ affordances: [affordance], sources: [{ id: "reveal", player_earned: true }] }] };
  const report = analyseRun({ sceneEntry: entry, openingText: "A desk has a drawer.", turns: [{ turn: 1, input: "Open the drawer.", text: "The door opens.", state: { scene_id: "B" } }], firstStep: [affordance] });
  assert.deepEqual(report.affordances[0], { entity_id: "drawer", first_shown_turn: 0, deadline_met: true });
  assert.equal(report.silent_transition, false);
  const late = analyseRun({ sceneEntry: entry, turns: [{ turn: 3, input: "Open the drawer.", text: "The drawer is here." }], firstStep: [affordance] });
  assert.equal(late.affordances[0].first_shown_turn, 3);
  assert.equal(late.affordances[0].deadline_met, false);
});

const reportAffordance = (entity_id, terms = [entity_id]) => ({ entity_id, name: entity_id, terms });
const reportScene = {
  scene_id: "1A",
  gates: [{
    affordances: [
      reportAffordance("player_laptop", ["laptop"]),
      reportAffordance("friend_drawer", ["drawer"]),
      reportAffordance("workstation_chair", ["chair"]),
      reportAffordance("friend_workstation", ["workstation"]),
      reportAffordance("key_evidence", [storyText("$key_evidence.noun")]),
    ],
    sources: [{ id: "earned", player_earned: true }],
  }],
};
const reportTurns = ({ chairShown }) => [
  { turn: 1, input: "Inspect the workstation.", text: `${chairShown ? "The chair is overturned beside the workstation. " : ""}${storyText("The drawer is ajar. $player.first's laptop is in her truck.")}`, state: { scene_id: "1A" } },
  { turn: 2, input: "Examine the papers in the drawer.", text: storyText("The workstation holds a drawer. $player.first finds the $key_evidence.noun."), state: { scene_id: "1A" } },
  { turn: 8, input: "Take the package.", text: "The park bench leads to the next scene.", state: { scene_id: "1B" } },
];

test("replicate 1 is not silent when every first-step affordance was shown", () => {
  const firstStep = reportScene.gates[0].affordances.slice(0, 4);
  const result = analyseRun({ sceneEntry: reportScene, turns: reportTurns({ chairShown: true }), firstStep, later: [reportScene.gates[0].affordances[4]] });
  assert.equal(result.transition_fired, true);
  assert.equal(result.transition_turn, 8);
  assert.equal(result.silent_transition, false);
});

test("replicate 3 stays silent when a first-step affordance was never shown", () => {
  const firstStep = reportScene.gates[0].affordances.slice(0, 4);
  const result = analyseRun({ sceneEntry: reportScene, turns: reportTurns({ chairShown: false }), firstStep, later: [reportScene.gates[0].affordances[4]] });
  assert.equal(result.affordances.find((item) => item.entity_id === "workstation_chair").first_shown_turn, null);
  assert.equal(result.silent_transition, true);
});

test("silent transition ignores earned-gate affordances absent from shown", () => {
  const shownItem = reportAffordance("shown_item", ["item"]);
  const absentItem = reportAffordance("absent_item", ["absent"]);
  const result = analyseRun({
    sceneEntry: { scene_id: "A", gates: [{ affordances: [shownItem, absentItem], sources: [{ player_earned: true }] }] },
    turns: [{ turn: 1, input: "Inspect the item.", text: "The item is here.", state: { scene_id: "B" } }],
    firstStep: [shownItem],
  });
  assert.equal(result.silent_transition, false);
});

test("unshown later affordances do not make a transition silent", () => {
  const firstStep = reportAffordance("first_item", ["first"]);
  const laterItem = reportAffordance("later_item", ["later"]);
  const result = analyseRun({
    sceneEntry: { scene_id: "A", gates: [{ affordances: [firstStep, laterItem], sources: [{ player_earned: true }] }] },
    turns: [{ turn: 1, input: "Inspect the first item.", text: "The first item is here.", state: { scene_id: "B" } }],
    firstStep: [firstStep],
    later: [laterItem],
  });
  assert.equal(result.affordances.find((item) => item.entity_id === "later_item").first_shown_turn, null);
  assert.equal(result.silent_transition, false);
});

test("a run without a transition is not silent", () => {
  const item = reportAffordance("item", ["item"]);
  const result = analyseRun({ sceneEntry: { scene_id: "A", gates: [{ affordances: [item], sources: [{ player_earned: true }] }] }, turns: [{ turn: 1, input: "Search the room.", text: "Nothing changes.", state: { scene_id: "A" } }], firstStep: [item] });
  assert.equal(result.transition_fired, false);
  assert.equal(result.silent_transition, false);
});

test("unseenTerms checks content words with grammar stops and simple plurals", () => {
  assert.deepEqual(unseenTerms({ command: "Open the drawer.", readText: "A drawer is in the desk." }), []);
  assert.deepEqual(unseenTerms({ command: "Open the lantern.", readText: "A drawer is here." }), ["lantern"]);
  assert.deepEqual(unseenTerms({ command: "Open the drawers.", readText: "A drawer is here." }), []);
  assert.deepEqual(unseenTerms({ command: "Open the drawer's lock.", readText: "A drawer is here." }), ["lock"]);
  assert.deepEqual(unseenTerms({ command: "Search my desk and look around.", readText: "A room." }), ["desk"]);
  assert.deepEqual(unseenTerms({ command: "Open the drawer’s lock.", readText: "A drawer." }), ["lock"]);
});

test("analyseRun reports unseen commands without rejected text in read history", () => {
  const report = analyseRun({
    sceneEntry: { scene_id: "A" }, openingText: "A desk is here.", turns: [
      { turn: 1, input: "Open the lantern.", text: "The lantern is visible." },
      { turn: 2, input: "Open the secret.", text: "The secret appears.", rejected: true },
      { turn: 3, input: "Open the secret.", text: "The secret appears." },
    ],
  });
  assert.deepEqual(report.unseen_commands, [
    { turn: 1, input: "Open the lantern.", unseen_terms: ["lantern"] },
    { turn: 2, input: "Open the secret.", unseen_terms: ["secret"] },
    { turn: 3, input: "Open the secret.", unseen_terms: ["secret"] },
  ]);
  assert.equal(report.unseen_command_count, 3);
});

test("aggregate reports unseen command rate and Markdown lists unseen commands", () => {
  const runs = [{ commands: ["Open the lantern.", "Open the drawer."], unseen_command_count: 1, unseen_commands: [{ turn: 1, input: "Open the lantern.", unseen_terms: ["lantern"] }] }];
  assert.equal(aggregate(runs).unseen_command_rate, 0.5);
  assert.match(formatMarkdown({ replicates: runs }), /Open the lantern.*unseen: lantern/);
});

test("turn records carry the draft trace into the turn log", () => {
  const trace = [{ command: "Shove the cart.", stop: null, refusals: [{ code: "narration_known_term_leak", term: "left behind as bait" }], raw_replies: ["{}"] }];
  const record = turnRecord({ turn: 1, input: "Shove the cart.", payload: { state: { scene_id: "A" }, draft_trace: trace }, text: "x" });
  assert.deepEqual(record.draft_trace, trace);
  assert.deepEqual(turnLog([record])[0].draft_trace, trace);
  assert.equal("draft_trace" in turnLog([turnRecord({ turn: 2, input: "Wait.", payload: {}, text: "x" })])[0], false);
});
