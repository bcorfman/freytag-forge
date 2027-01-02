import assert from "node:assert/strict";
import test from "node:test";

import { createCommandHistory, nextPageScroll } from "./interaction.js";

test("advances by one screenful while leaving about two lines to reread", () => {
  assert.equal(nextPageScroll({ scrollTop: 20, clientHeight: 600, scrollHeight: 1600, lineHeight: 31 }), 558);
  assert.equal(nextPageScroll({ scrollTop: 1200, clientHeight: 600, scrollHeight: 1600, lineHeight: 31 }), 1000);
});

test("command history is newest first and restores the unsent draft", () => {
  const history = createCommandHistory();
  history.record("alpha");
  history.record("beta");

  assert.equal(history.navigate(-1, "dra"), "beta");
  assert.equal(history.navigate(-1, "beta"), "alpha");
  assert.equal(history.navigate(-1, "alpha"), "alpha");
  assert.equal(history.navigate(1, "alpha"), "beta");
  assert.equal(history.navigate(1, "beta"), "dra");
  assert.equal(history.navigate(1, "dra"), "dra");
});

test("clearing history removes commands and the saved draft", () => {
  const history = createCommandHistory();
  history.record("old");
  history.clear();
  assert.equal(history.navigate(-1, "new draft"), "new draft");
});
