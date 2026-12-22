import { laterAffordances, firstStepAffordances, mentions, normalizeText } from "./affordances.js";

// BLIND_PLAYER_BREAK_POLICY controls game-break choices: "return" (the default)
// preserves the non-destructive behavior, while "proceed" commits the consequence.

export function gameBreakPolicy(env = process.env) {
  const policy = env.BLIND_PLAYER_BREAK_POLICY == null || env.BLIND_PLAYER_BREAK_POLICY === ""
    ? "return"
    : String(env.BLIND_PLAYER_BREAK_POLICY);
  if (policy !== "return" && policy !== "proceed") {
    throw new Error(`BLIND_PLAYER_BREAK_POLICY must be "return" or "proceed"; got ${policy}.`);
  }
  return policy;
}

function stateEvidence(state) {
  if (!state || typeof state !== "object") return null;
  return Object.fromEntries(["scene_id", "turn_index", "pending_game_break"]
    .filter((field) => Object.hasOwn(state, field))
    .map((field) => [field, state[field]]));
}

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export async function handleGameBreak(page, payload = {}, { policy = "return", timeoutMs = 30_000, nextPayload = null } = {}) {
  if (policy !== "return" && policy !== "proceed") throw new Error(`Game-break policy must be "return" or "proceed"; got ${policy}.`);
  const panel = page.locator("#game-break-panel");
  let visible = false;
  try { visible = await panel.isVisible(); } catch { visible = false; }
  if (!payload.game_break && !visible) return null;
  const reasonLocator = page.locator("#game-break-reason");
  const reason = (await reasonLocator.textContent().catch(() => "")) || payload.game_break?.reason || null;
  const decision = policy === "proceed" ? "proceed" : "return_to_scene";
  const before = stateEvidence(payload.state);
  const record = {
    warning_id: payload.game_break?.warning_id ?? null,
    reason,
    policy,
    decision,
    outcome: "timeout",
    before,
    after: stateEvidence(nextPayload?.state),
  };
  try {
    await page.locator(policy === "proceed" ? "#proceed-button" : "#return-to-scene-button").click({ timeout: Math.max(0, timeoutMs) });
  } catch {
    return record;
  }
  const deadline = Date.now() + Math.max(0, timeoutMs);
  while (true) {
    try {
      if (!(await panel.isVisible())) {
        record.outcome = policy === "proceed" ? "proceeded" : "returned";
        record.after = stateEvidence(nextPayload?.state);
        return record;
      }
    } catch {
      return record;
    }
    if (Date.now() >= deadline) return record;
    await delay(Math.min(10, Math.max(1, deadline - Date.now())));
  }
}

const CANONICAL_PLAYER_SYSTEM =
  "You are a player at a text adventure. You only know what you have read on the screen. " +
  "Write one active command for the next turn. Use an imperative verb and a direct object. " +
  "Name your own things with first-person possessive words such as my laptop. " +
  "Do not write I, do not refuse or restrain an action, and do not wait or merely listen. " +
    "End the command with a period. Reply with one command.";

const RAW_PLAYER_SYSTEM =
  "You are a player at a text adventure. You only know what you have read on the screen. " +
  "Write one natural command as a person would type it. Polite requests, pronouns, corrections of an earlier command, and listening when there is something to hear are allowed. " +
  "Do not write JSON or explain your command. Reply with one command.";

export const PROFILES = {
  canonical: { name: "canonical", system: CANONICAL_PLAYER_SYSTEM },
  raw: { name: "raw", system: RAW_PLAYER_SYSTEM },
};

export function playerModel(environment = process.env) {
  return environment.E2E_PLAYER_MODEL || "gpt-5.6-luna";
}

export function profileInfo(profile = process.env.BLIND_PLAYER_PROFILE) {
  const requested = profile == null || profile === "" ? "canonical" : String(profile);
  const known = Object.hasOwn(PROFILES, requested);
  return { profile: known ? requested : "canonical", requested, warning: known ? null : `Unknown blind-player profile ${requested}; using canonical.` };
}

const PLAYER_SCHEMA = {
  type: "object",
  properties: { command: { type: "string" } },
  required: ["command"],
  additionalProperties: false,
};

export function playerPrompt({ transcript = "", status = "", profile } = {}) {
  const selected = profileInfo(profile);
  return {
    system: selected.profile === "raw" ? RAW_PLAYER_SYSTEM : CANONICAL_PLAYER_SYSTEM,
    user: `Screen transcript:\n${String(transcript)}\n\nStatus line:\n${String(status)}`,
  };
}

function outputText(response) {
  if (typeof response?.output_text === "string") return response.output_text;
  for (const item of response?.output || []) {
    for (const content of item?.content || []) {
      if (content?.type === "output_text" && typeof content.text === "string") return content.text;
    }
  }
  return "";
}

export function validateCommand(command, profile = "canonical") {
  const selected = profileInfo(profile).profile;
  const problems = [];
  if (typeof command !== "string" || !command.trim()) return { ok: false, problems: ["command must be text"] };
  if (selected === "raw") {
    if (command.includes("\n")) problems.push("command must not contain a newline");
    const words = command.trim().match(/\S+/g) || [];
    if (words.length < 1 || words.length > 40) problems.push("use 1 to 40 words");
    return { ok: problems.length === 0, problems };
  }
  const value = command.trim();
  const words = value.match(/\S+/g) || [];
  if (/^I\b/i.test(value)) problems.push("start with an imperative, not I");
  if (/\b(do not|don't|without|avoid|never|can't|cannot)\b/i.test(value)) problems.push("do not use restraint words");
  if (/^(wait|listen|keep watch|stand still|continue waiting)\b/i.test(value.replace(/[.!?]+$/, "").trim())) {
    problems.push("use an active event, not waiting or passive listening");
  }
  if (!value.endsWith(".")) problems.push("end with a period");
  if (words.length < 2 || words.length > 25) problems.push("use 2 to 25 words");
  return { ok: problems.length === 0, problems };
}

export async function askPlayer({ transcript, status, profile, environment = process.env, fetchImpl = fetch, cap = 20, counter = { calls: 0 }, totalCounter = null, totalCap = cap } = {}) {
  if (!environment.OPENAI_API_KEY) throw new Error("Blind player requires OPENAI_API_KEY.");
  const selected = profileInfo(profile === undefined ? environment.BLIND_PLAYER_PROFILE : profile);
  const billedCounter = totalCounter || counter;
  const prompt = playerPrompt({ transcript, status, profile: selected.profile });
  let retry = false;
  let problems = [];
  while (true) {
    if (counter.calls >= cap) throw new Error(`Blind player model call cap reached (${cap}).`);
    if (billedCounter.calls >= totalCap) throw new Error(`Blind player total model call cap reached (${totalCap}) for this replicate.`);
    counter.calls += 1;
    if (billedCounter !== counter) billedCounter.calls += 1;
    const user = retry
      ? `${prompt.user}\n\nThe previous command was invalid. Fix these problems: ${problems.join("; ")}`
      : prompt.user;
    const response = await fetchImpl("https://api.openai.com/v1/responses", {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${environment.OPENAI_API_KEY}` },
      body: JSON.stringify({
        model: playerModel(environment),
        store: false,
        input: [{ role: "system", content: prompt.system }, { role: "user", content: user }],
        text: { format: { type: "json_schema", name: "blind_player_command", strict: true, schema: PLAYER_SCHEMA } },
      }),
    });
    if (!response.ok) throw new Error(`Blind player request failed with HTTP ${response.status}.`);
    const payload = await response.json();
    for (const [field, usageField] of [["input_tokens", "input_tokens"], ["cached_input_tokens", "input_tokens_details.cached_tokens"], ["output_tokens", "output_tokens"]]) {
      const value = usageField === "input_tokens_details.cached_tokens"
        ? payload?.usage?.input_tokens_details?.cached_tokens
        : payload?.usage?.[usageField];
      const amount = Number.isFinite(value) && value >= 0 ? value : 0;
      counter[field] = (counter[field] || 0) + amount;
      if (billedCounter !== counter) billedCounter[field] = (billedCounter[field] || 0) + amount;
    }
    let result;
    try { result = JSON.parse(outputText(payload)); } catch (error) { throw new Error("Blind player returned invalid JSON.", { cause: error }); }
    const checked = validateCommand(result?.command, selected.profile);
    if (checked.ok) return selected.profile === "raw" ? result.command : result.command.trim();
    if (retry) throw new Error(`Blind player returned an invalid command twice: ${checked.problems.join("; ")}`);
    retry = true;
    problems = checked.problems;
  }
}

function allAffordances(scene) {
  const items = [...firstStepAffordances({ scenes: [scene] }, scene?.scene_id), ...laterAffordances({ scenes: [scene] }, scene?.scene_id)];
  return [...new Map(items.map((item) => [item.entity_id, item])).values()];
}

function newIds(current, previous, field) {
  const before = new Set(previous?.state?.[field] || []);
  return (current?.state?.[field] || []).filter((id) => !before.has(id));
}

function sourceForId(scene, id) {
  return (scene?.gates || []).flatMap((gate) => gate.sources || []).find((source) => source.id === id);
}

function contentWords(value) {
  return new Set((normalizeText(value).match(/[a-z]{4,}/g) || []));
}

const unseenStopWords = new Set([
  "the", "a", "an", "my", "of", "for", "in", "on", "to", "and", "with", "from", "at", "it", "its", "this", "that",
  "search", "examine", "inspect", "read", "open", "take", "pull", "look", "check", "use", "go", "walk", "talk", "ask",
  "question", "investigate", "clues", "around", "into", "out", "up", "down", "off", "over",
]);

function unseenWordMatch(word, readWords) {
  if (readWords.has(word)) return true;
  if (word.endsWith("s") && word.length > 3 && readWords.has(word.slice(0, -1))) return true;
  return [...readWords].some((candidate) => candidate.endsWith("s") && candidate.length > 3 && candidate.slice(0, -1) === word);
}

export function unseenTerms({ command = "", readText = "" } = {}) {
  const words = normalizeText(command).replace(/([a-z]+)'s\b/g, "$1").match(/[a-z]{3,}/g) || [];
  const readWords = new Set(normalizeText(readText).match(/[a-z]{3,}/g) || []);
  return [...new Set(words.filter((word) => !unseenStopWords.has(word) && !unseenWordMatch(word, readWords)))];
}

export function turnRecord({ turn, input, raw_input = input, profile = "canonical", profile_requested, profile_warning, payload = {}, text, game_break = null }) {
  const selected = profileInfo(profile);
  const requested = profile_requested ?? selected.requested;
  const warning = profile_warning ?? selected.warning;
  const attemptBundle = payload.attempt_bundle
    ? { ...payload.attempt_bundle, profile: selected.profile, ...(warning ? { profile_warning: warning } : {}) }
    : null;
  return {
    turn,
    input,
    raw_input,
    profile: selected.profile,
    ...(requested !== selected.profile ? { profile_requested: requested } : {}),
    ...(warning ? { profile_warning: warning } : {}),
    text,
    clarification: payload.clarification || null,
    question_turn: Boolean(payload.clarification),
    story_complete: Boolean(payload.story_complete || payload.state?.story_complete),
    state: payload.state,
    grounding_ids: (payload.segments || []).flatMap((segment) => segment.grounding_ids || []),
    delivery: payload.delivery || {},
    semantic_match: payload.semantic_match || null,
    prompt: payload.prompt || null,
    attempt_bundle: attemptBundle,
    pacing_replay: payload.pacing_replay ?? null,
    ...(payload.draft_trace ? { draft_trace: payload.draft_trace } : {}),
    game_break,
  };
}

export function collectPrompts(turns = []) {
  return turns.flatMap((turn) => {
    const prompt = turn?.prompt;
    const validObject = prompt && typeof prompt === "object" && !Array.isArray(prompt)
      && typeof prompt.system === "string" && prompt.system.trim()
      && typeof prompt.user === "string" && prompt.user.trim();
    const validString = typeof prompt === "string" && prompt.trim();
    return validObject || validString ? [{ turn: turn.turn, prompt }] : [];
  });
}

export function promptsCategory(category) {
  return category === "blind-player" ? "blind-player-prompts" : category.replace(/^blind-player(?=-r\d+$)/, "blind-player-prompts");
}

export function collectBundles(turns = []) {
  return turns.flatMap((turn) => turn?.attempt_bundle ? [{ turn: turn.turn, attempt_bundle: turn.attempt_bundle }] : []);
}

export function bundlesCategory(category) {
  return category === "blind-player" ? "blind-player-bundles" : category.replace(/^blind-player(?=-r\d+$)/, "blind-player-bundles");
}

export function turnLog(turns = []) {
  return turns.map(({ turn, input, raw_input = input, profile = "canonical", profile_requested, profile_warning, text, state, pacing_replay, draft_trace, fired_pacing_event_ids, grounding_ids, semantic_match, story_complete, rejected, rejection, attempt_bundle, game_break = null, clarification = null, question_turn = false }) => {
    const revealSelection = attempt_bundle && typeof attempt_bundle === "object" && !Array.isArray(attempt_bundle)
      && attempt_bundle.reveal_selection && typeof attempt_bundle.reveal_selection === "object" && !Array.isArray(attempt_bundle.reveal_selection)
      ? attempt_bundle.reveal_selection
      : null;
    const matchedCandidate = typeof revealSelection?.matched === "string" ? revealSelection.matched : null;
    const shortlistIds = Array.isArray(revealSelection?.shortlist_ids) && revealSelection.shortlist_ids.every((id) => typeof id === "string")
      ? revealSelection.shortlist_ids
      : [];
    const candidatesOffered = [...new Set(shortlistIds)];
    if (matchedCandidate !== null && !candidatesOffered.includes(matchedCandidate)) candidatesOffered.push(matchedCandidate);
    return {
      turn,
      input,
      raw_input,
      profile,
      ...(profile_requested ? { profile_requested } : {}),
      ...(profile_warning ? { profile_warning } : {}),
      text,
      ...(question_turn ? { clarification, question_turn: true } : {}),
      rejected: Boolean(rejected) && !question_turn,
      story_complete: Boolean(story_complete),
      rejection: rejection ?? null,
      scene_id: state?.scene_id ?? null,
      turn_index: state?.turn_index ?? null,
      turns_since_entry: state?.turns_since_scene_entry ?? null,
      pacing_replay: pacing_replay && typeof pacing_replay === "object" && !Array.isArray(pacing_replay)
        && Array.isArray(pacing_replay.fired_event_ids) && Array.isArray(pacing_replay.null_grounding_ids) ? pacing_replay : null,
      fired_pacing_event_ids: Array.isArray(state?.fired_pacing_event_ids) && state.fired_pacing_event_ids.every((id) => typeof id === "string") ? state.fired_pacing_event_ids : null,
      semantic_match: semantic_match ?? null,
      grounding_ids: grounding_ids || [],
      candidates_offered: candidatesOffered,
      matched_candidate: matchedCandidate,
      transition_cause: attempt_bundle?.transition_cause ?? null,
      outcome: attempt_bundle?.outcome ?? null,
      ...(draft_trace ? { draft_trace } : {}),
      game_break,
    };
  });
}

function realizationMatch(text, realization) {
  const words = contentWords(realization);
  if (!words.size) return false;
  const shown = contentWords(text);
  return [...words].filter((word) => shown.has(word)).length >= Math.ceil(words.size / 2);
}

function entryText(scene) {
  return scene?.entry_text || scene?.entry_material?.text || scene?.entry_material?.bridge_text || scene?.entry_material?.entry_text || "";
}

export function analyseRun({ sceneEntry, nextSceneEntry, turns = [], firstStep = [], later = [], sceneMapSources = [], openingText = "", stopped_on_rejections = false, profile } = {}) {
  const storyTurns = turns.filter((turn) => turn.question_turn !== true);
  const profiles = [...new Set(turns.map((turn) => turn.profile).filter(Boolean))];
  const runProfile = profile || (profiles.length > 1 ? "mixed" : profiles[0] || "canonical");
  const affordances = [...new Map([...firstStep, ...later].map((item) => [item.entity_id, item])).values()];
  const rejectedTurns = storyTurns.filter((turn) => turn.rejected === true).map(({ turn, input, rejection }) => ({ turn, input, rejection }));
  const committedTurns = storyTurns.filter((turn) => turn.state != null && turn.rejected !== true);
  const transitionIndex = committedTurns.findIndex((turn) => turn.state.scene_id && turn.state.scene_id !== sceneEntry?.scene_id);
  const transitionTurn = transitionIndex < 0 ? null : committedTurns[transitionIndex].turn;
  const transitionBundle = transitionIndex < 0 ? null : committedTurns[transitionIndex].attempt_bundle;
  const ending_reached = turns.some((turn) => turn.story_complete === true);
  const handoffAfterTurns = typeof sceneEntry?.handoff_after_turns === "number" ? sceneEntry.handoff_after_turns : null;
  const bundleExitCauses = { earned: "play", forced: "forced", timer: "timer" };
  const exitCause = ending_reached
    ? "ending"
    : transitionBundle?.transition_cause in bundleExitCauses
    ? bundleExitCauses[transitionBundle.transition_cause]
    : transitionTurn == null
    ? "none"
    : handoffAfterTurns == null
      ? "unknown"
      : transitionTurn < handoffAfterTurns
        ? "play"
        : "timer";
  const upto = transitionTurn == null ? storyTurns.length : storyTurns.findIndex((turn) => turn.turn === transitionTurn) + 1;
  const shown = affordances.map((item) => {
    const entries = [{ turn: 0, text: openingText }, ...storyTurns.slice(0, upto).filter((turn) => turn.rejected !== true)];
    const hit = entries.find((turn) => mentions(turn.text, item.terms || [item.name, ...(item.aliases || [])]));
    return {
      entity_id: item.entity_id,
      first_shown_turn: hit?.turn ?? null,
      ...(firstStep.some((candidate) => candidate.entity_id === item.entity_id) ? { deadline_met: Boolean(hit && hit.turn <= 1) } : {}),
    };
  });
  const stuckTurns = [];
  let previous = null;
  for (const turn of storyTurns) {
    if (turn.rejected === true || turn.state == null || turn.game_break != null) continue;
    const names = [...firstStep, ...later];
    const mentionsAffordance = names.some((item) => mentions(turn.input, item.terms || [item.name, ...(item.aliases || [])]));
    const addedStorylet = newIds(turn, previous, "fired_storylet_ids").length > 0;
    const addedGrounding = (turn.grounding_ids || []).some((id) => !(previous?.grounding_ids || []).includes(id));
    if (!mentionsAffordance && !addedStorylet && !addedGrounding) stuckTurns.push(turn);
    previous = turn;
  }
  const stuckRuns = [];
  for (let i = 0; i < stuckTurns.length; i += 1) {
    const run = [stuckTurns[i]];
    while (stuckTurns[i + 1]?.turn === run.at(-1).turn + 1) run.push(stuckTurns[++i]);
    if (run.length >= 3) stuckRuns.push(run.map(({ turn, input, text }) => ({ turn, input, text })));
  }
  const gateEarned = (sceneEntry?.gates || []).filter((gate) => (gate.sources || []).some((source) => source.player_earned));
  const firstStepIds = new Set(firstStep.map((item) => item.entity_id));
  const shownById = new Map(shown.map((entry) => [entry.entity_id, entry]));
  const silentTransition = transitionIndex >= 0 && gateEarned.some((gate) => (gate.affordances || []).some((item) => {
    if (!firstStepIds.has(item.entity_id)) return false;
    const entry = shownById.get(item.entity_id);
    return entry != null && entry.first_shown_turn == null;
  }));
  const unseenCommands = [];
  for (const [index, turn] of storyTurns.entries()) {
    const readText = [openingText, ...storyTurns.slice(0, index).filter((candidate) => candidate.rejected !== true).map((candidate) => candidate.text)].filter(Boolean).join(" ");
    const unseen = unseenTerms({ command: turn.input, readText });
    if (unseen.length) unseenCommands.push({ turn: turn.turn, input: turn.input, unseen_terms: unseen });
  }
  const semantic_matches = storyTurns
    .filter((turn) => turn.semantic_match != null)
    .map((turn) => ({ turn: turn.turn, input: turn.input, ran: turn.semantic_match.ran, matched: turn.semantic_match.matched }));
  const delivery = [];
  const pacing = [];
  let previousTurn = null;
  for (const turn of committedTurns) {
    const newStorylets = newIds(turn, previousTurn, "fired_storylet_ids");
    const newGrounding = (turn.grounding_ids || []).filter((id) => !(previousTurn?.grounding_ids || []).includes(id));
    for (const id of [...newStorylets, ...newGrounding]) delivery.push({ source_id: id, turn: turn.turn, must_convey_misses: turn.delivery?.must_convey_misses || [] });
    for (const id of newIds(turn, previousTurn, "fired_pacing_event_ids")) {
      const source = sourceForId(sceneEntry, id) || sceneMapSources.find((candidate) => candidate.id === id);
      const realizations = source?.realizations || source?.realization_texts || [];
      for (const realization of Array.isArray(realizations) ? realizations : [realizations]) pacing.push({ source_id: id, turn: turn.turn, matched: realizationMatch(turn.text, realization), realization });
    }
    previousTurn = turn;
  }
  const nextEntry = normalizeText(entryText(nextSceneEntry));
  const transition = transitionIndex < 0 ? null : committedTurns[transitionIndex];
  const transitionText = normalizeText(transition?.text);
  const entryStart = transitionText.lastIndexOf(nextEntry);
  const finalSegmentMatches = Boolean(nextEntry && transitionText.endsWith(nextEntry));
  const transitionPrefixContainsEntry = entryStart > 0 && transitionText.slice(0, entryStart).includes(nextEntry);
  const priorContainsEntry = nextEntry ? committedTurns.slice(0, transitionIndex < 0 ? committedTurns.length : transitionIndex).some((turn) => normalizeText(turn.text).includes(nextEntry)) : false;
  const l3 = {
    delivery,
    must_convey: delivery,
    pacing,
    pacing_realizations: pacing,
    transition: { turn: transitionTurn, final_segment_matches_entry: finalSegmentMatches, prior_contains_entry: priorContainsEntry, earlier_segment_contains_entry: transitionPrefixContainsEntry, no_skip_or_restart: finalSegmentMatches && !priorContainsEntry && !transitionPrefixContainsEntry },
  };
  const gameBreaks = storyTurns.map((turn) => turn.game_break).filter(Boolean);
  const gameBreakCount = gameBreaks.length;
  return { profile: runProfile, turn_count: storyTurns.length, ending_reached, stopped_on_rejections, rejected_count: rejectedTurns.length, rejected_turns: rejectedTurns, bundle_rejected_turns: storyTurns.filter((turn) => turn.rejected === true && turn.attempt_bundle != null).length, game_break_count: gameBreakCount, game_break_returned_count: gameBreaks.filter((breakRecord) => breakRecord.outcome === "returned").length, game_break_proceeded_count: gameBreaks.filter((breakRecord) => breakRecord.outcome === "proceeded").length, game_break_timeout_count: gameBreaks.filter((breakRecord) => breakRecord.outcome === "timeout").length, transition_fired: transitionIndex >= 0, transition_turn: transitionTurn, handoff_after_turns: handoffAfterTurns, exit_cause: exitCause, exit_transition_cause: ending_reached ? null : transitionBundle?.transition_cause ?? null, affordances: shown, stuck_turns: stuckTurns.map((turn) => turn.turn), stuck_runs: stuckRuns, silent_transition: silentTransition, unseen_commands: unseenCommands, unseen_command_count: unseenCommands.length, semantic_matches, l3 };
}

export function aggregate(runs = []) {
  const count = runs.length || 1;
  const shown = [...new Set(runs.flatMap((run) => (run.affordances || []).map((item) => item.entity_id)))];
  const rejectedCount = runs.reduce((sum, run) => sum + (run.rejected_count ?? run.rejected_turns?.length ?? 0), 0);
  const turnCount = runs.reduce((sum, run) => sum + (run.turn_count ?? run.turns?.length ?? 0), 0);
  const commandCount = runs.reduce((sum, run) => sum + (run.commands?.length ?? run.turns?.length ?? run.turn_count ?? 0), 0);
  const gameBreakCount = runs.reduce((sum, run) => sum + (run.game_break_count ?? 0), 0);
  const gameBreakReturnedCount = runs.reduce((sum, run) => sum + (run.game_break_returned_count ?? 0), 0);
  const gameBreakProceededCount = runs.reduce((sum, run) => sum + (run.game_break_proceeded_count ?? 0), 0);
  const gameBreakTimeoutCount = runs.reduce((sum, run) => sum + (run.game_break_timeout_count ?? 0), 0);
  return {
    replicates: runs.length,
    profile: [...new Set(runs.map((run) => run.profile).filter(Boolean))].length > 1 ? "mixed" : (runs[0]?.profile || "canonical"),
    transition_rate: runs.filter((run) => run.transition_fired).length / count,
    play_exit_rate: runs.filter((run) => run.exit_cause === "play").length / count,
    forced_exit_rate: runs.filter((run) => run.exit_cause === "forced").length / count,
    timer_exit_rate: runs.filter((run) => run.exit_cause === "timer").length / count,
    mean_transition_turn: runs.filter((run) => run.transition_turn != null).reduce((sum, run) => sum + run.transition_turn, 0) / (runs.filter((run) => run.transition_turn != null).length || 1),
    affordances_shown_by_deadline_rate: Object.fromEntries(shown.map((id) => [id, runs.filter((run) => run.affordances?.find((item) => item.entity_id === id)?.deadline_met).length / count])),
    stuck_run_count: runs.reduce((sum, run) => sum + (run.stuck_runs?.length || 0), 0),
    silent_transition_rate: runs.filter((run) => run.silent_transition).length / count,
    rejected_count: rejectedCount,
    ending_reached: runs.some((run) => run.ending_reached === true),
    rejected_turn_rate: rejectedCount / (turnCount || 1),
    game_break_count: gameBreakCount,
    game_break_returned_count: gameBreakReturnedCount,
    game_break_proceeded_count: gameBreakProceededCount,
    game_break_timeout_count: gameBreakTimeoutCount,
    game_break_rate: gameBreakCount / (turnCount || 1),
    game_break_returned_rate: gameBreakReturnedCount / (turnCount || 1),
    game_break_proceeded_rate: gameBreakProceededCount / (turnCount || 1),
    game_break_timeout_rate: gameBreakTimeoutCount / (turnCount || 1),
    stopped_on_rejections_count: runs.filter((run) => run.stopped_on_rejections).length,
    unseen_command_rate: runs.reduce((sum, run) => sum + (run.unseen_command_count || 0), 0) / (commandCount || 1),
  };
}

export function aggregateByScene(replicates = []) {
  const byScene = {};
  for (const replicate of replicates) {
    for (const run of replicate.scenes || []) {
      (byScene[run.scene] ||= []).push(run);
    }
  }
  return Object.fromEntries(Object.entries(byScene).map(([scene, runs]) => [scene, aggregate(runs)]));
}

export function sceneIdsForRun(sceneOrder, value) {
  if (value == null || value === "" || value === "all") return [...sceneOrder];
  const ids = value.split(",").map((scene) => scene.trim()).filter(Boolean);
  const valid = new Set(sceneOrder);
  if (ids.some((scene) => !valid.has(scene))) throw new Error("E2E_BLIND_SCENES must contain only scene ids from pacing.sceneOrder.");
  if (ids.some((scene, index) => scene !== sceneOrder[index])) throw new Error("E2E_BLIND_SCENES must be a prefix of pacing.sceneOrder.");
  return ids;
}

export function formatMarkdown(report) {
  if (report.scene === "all") {
    const scenes = [...new Set((report.replicates || []).flatMap((replicate) => (replicate.scenes || []).map((run) => run.scene)))];
    const blocks = scenes.map((scene) => {
      const runs = (report.replicates || []).flatMap((replicate) => (replicate.scenes || []).filter((run) => run.scene === scene));
      return formatMarkdown({ ...report, scene, replicates: runs, aggregate: report.by_scene?.[scene] });
    });
    return `# blind-player E2E evaluation — all scenes\n\n${blocks.join("\n")}`;
  }
  const runs = report.replicates || [];
  const rejectedCount = report.aggregate?.rejected_count ?? runs.reduce((sum, run) => sum + (run.rejected_count ?? run.rejected_turns?.length ?? 0), 0);
  const aggregate = report.aggregate || {};
  const unseen = runs.flatMap((run) => (run.unseen_commands || []).map((item) => `- Turn ${item.turn}: ${item.input} — unseen: ${item.unseen_terms.join(", ")}`));
  const exitLines = runs.map((run, index) => `- Replicate ${run.replicate ?? index + 1}: exit=${run.exit_cause ?? "unknown"}, ending=${Boolean(run.ending_reached)}, transition turn=${run.transition_turn ?? "none"}, timer turn=${run.handoff_after_turns ?? "unknown"}`);
  const semanticSections = runs.map((run, index) => {
    const entries = run.semantic_matches || [];
    const lines = entries.length
      ? entries.map((entry) => `- Turn ${entry.turn}: ${entry.input} — ran: ${entry.ran}, matched: ${entry.matched ?? "none"}`)
      : ["The server did not return it."];
    return `## Semantic reveal fallback — replicate ${run.replicate ?? index + 1}\n\n${lines.join("\n")}`;
  });
  const turnSections = runs.map((run, index) => {
    const lines = (run.turns || []).map((turn) => `- t${turn.turn} ${turn.input} -> ${String(turn.text || "").replace(/\s+/g, " ").slice(0, 200)}`);
    return `## Turns — replicate ${run.replicate ?? index + 1}\n\n${lines.length ? lines.join("\n") : "None"}`;
  });
  const markdownReport = {
    ...report,
    replicates: runs.map(({ prompts, bundles, ...run }) => run),
  };
  return `# blind-player E2E evaluation\n\nProfile: ${aggregate.profile ?? "unknown"}${aggregate.profile === "mixed" ? " (run contains multiple profiles)" : ""}\n\nRejected turns: ${rejectedCount}\n\nPlay exit rate: ${aggregate.play_exit_rate ?? "unknown"}\nForced exit rate: ${aggregate.forced_exit_rate ?? "unknown"}\nTimer exit rate: ${aggregate.timer_exit_rate ?? "unknown"}\n\n## Exits\n\n${exitLines.length ? exitLines.join("\n") : "None"}\n\n${unseen.length ? `## Unseen commands\n\n${unseen.join("\n")}\n\n` : ""}${turnSections.length ? turnSections.join("\n\n") : "## Turns\n\nNone"}\n\n${semanticSections.length ? semanticSections.join("\n\n") : "## Semantic reveal fallback\n\nThe server did not return it."}\n\n${JSON.stringify(markdownReport, null, 2)}\n`;
}

export function artifactReport(report, allMode = report?.scene === "all") {
  return {
    ...report,
    replicates: (report.replicates || []).map((replicate) => {
      if (allMode) return { ...replicate, scenes: (replicate.scenes || []).map(({ prompts, bundles, ...scene }) => scene) };
      const { prompts, bundles, ...scene } = replicate;
      return scene;
    }),
  };
}
