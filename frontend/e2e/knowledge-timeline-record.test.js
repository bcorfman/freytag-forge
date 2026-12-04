import test from "node:test";
import assert from "node:assert/strict";

import {
  buildKnowledgeTimelineReport,
  isFixedRefusalLine,
  recordTurnOutcome,
} from "./knowledge-timeline-record.js";
import { storyText } from "./story-view.js";

test("records a committed redacted audit without segment text", () => {
  const record = recordTurnOutcome({
    input: storyText("Search the drawer for $friend.first's research."),
    status: 200,
    headers: {},
    body: {
      knowledge_audit: {
        context_candidate_ids: ["k_sl_1a_b_r2"],
        provider_selected_ids: ["k_sl_1a_b_r2"],
        resolved_source_ids: ["k_sl_1a_b_r2/pkg"],
        accepted_segments: [{ kind: "narration", speaker_id: null, grounding_ids: ["k_sl_1a_b_r2"], text: "secret" }],
        result: "committed",
        rejection_code: null,
        recovery_used: false,
        guard_retry_used: false,
      },
    },
    version: { sha: "abc", channel: "staging" },
  });
  assert.deepEqual(record.provider_selected_ids, ["k_sl_1a_b_r2"]);
  assert.deepEqual(record.accepted_segments, [{ kind: "narration", speaker_id: null, grounding_ids: ["k_sl_1a_b_r2"] }]);
  assert.equal("text" in record.accepted_segments[0], false);
});

test("records a rejected turn from its rejection header", () => {
  const record = recordTurnOutcome({
    input: "Check the front gate.",
    status: 409,
    headers: { "x-freytag-rejection-code": "UNKNOWN_KNOWLEDGE_SELECTION" },
    body: { detail: "rejected" },
    version: { sha: "abc" },
  });
  assert.equal(record.rejection_code, "UNKNOWN_KNOWLEDGE_SELECTION");
  assert.deepEqual(record.context_candidate_ids, []);
  assert.equal(record.result, null);
});

test("recognizes only the fixed refusal lines", () => {
  assert.equal(isFixedRefusalLine("I don't understand. Can you try something else?"), true);
  assert.equal(isFixedRefusalLine("I don't see the item you're referring to."), true);
  assert.equal(isFixedRefusalLine("Nothing comes of that. Try something else."), true);
  assert.equal(isFixedRefusalLine("  Nothing comes of that. Try something else.  \n"), true);
  assert.equal(isFixedRefusalLine("selected knowledge is not eligible for this turn"), false);
  assert.equal(isFixedRefusalLine(""), false);
});

test("records diagnostic-off responses with empty and null audit values", () => {
  const record = recordTurnOutcome({ input: storyText("Examine $friend.first's phone."), status: 200, headers: {}, body: {}, version: {} });
  assert.deepEqual(record.context_candidate_ids, []);
  assert.deepEqual(record.accepted_segments, []);
  assert.equal(record.rejection_code, null);
  assert.equal(record.recovery_used, null);
  assert.equal(record.guard_retry_used, null);
  assert.deepEqual(buildKnowledgeTimelineReport({}, [record]).records, [record]);
  assert.equal(buildKnowledgeTimelineReport({}, [record]).rejection_contract, null);
});

test("includes the rejected-turn contract without changing timeline records", () => {
  const record = recordTurnOutcome({ input: "Probe the future lead.", status: 409, headers: {}, body: {}, version: {} });
  const contract = {
    status: record.status,
    rejection_code: record.rejection_code,
    visible_line: "I don't understand. Can you try something else?",
    diagnostic_detail_exposed: true,
    turn_index: 5,
  };
  const report = buildKnowledgeTimelineReport({}, [record], contract);
  assert.deepEqual(report.records, [record]);
  assert.deepEqual(report.rejection_contract, contract);
});
