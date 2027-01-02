import "./styles.css";
import { nextPending, turnRequestBody } from "./clarification.js";
import { createCommandHistory, nextPageScroll } from "./interaction.js";
import { inputAllowed, turnBlocks } from "./turn_rendering.js";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
const DEPLOYMENT_CHANNEL = (import.meta.env.VITE_DEPLOYMENT_CHANNEL || "production").trim();
const DEFAULT_SESSION_PAYLOAD = { story_id: "continuity_initiative" };

const transcriptElement = document.querySelector("#transcript");
const statusLineElement = document.querySelector("#status-line");
const commandFormElement = document.querySelector("#command-form");
const commandInputElement = document.querySelector("#command-input");
const sendButtonElement = document.querySelector("#send-button");
const newGameButtonElement = document.querySelector("#new-game-button");
const nonProductionBadgeElement = document.querySelector("#non-production-badge");
const gameBreakPanelElement = document.querySelector("#game-break-panel");
const gameBreakReasonElement = document.querySelector("#game-break-reason");
const proceedButtonElement = document.querySelector("#proceed-button");
const returnToSceneButtonElement = document.querySelector("#return-to-scene-button");
const moreButtonElement = document.querySelector("#more");
const commandHistory = createCommandHistory();

let sessionId = "";
let busy = false;
let pendingClarification = null;
let pendingGameBreak = null;
let storyComplete = false;

if (DEPLOYMENT_CHANNEL !== "production") {
  nonProductionBadgeElement.hidden = false;
}

function setBusy(nextBusy) {
  busy = nextBusy;
  const allowed = inputAllowed({ busy: nextBusy, storyComplete, pendingGameBreak, sessionId });
  commandInputElement.disabled = !allowed;
  sendButtonElement.disabled = !allowed;
  newGameButtonElement.disabled = nextBusy;
}

function setGameBreak(gameBreak) {
  pendingGameBreak = gameBreak || null;
  gameBreakPanelElement.hidden = !pendingGameBreak;
  if (pendingGameBreak) {
    gameBreakReasonElement.textContent = pendingGameBreak.reason;
  }
  setBusy(busy);
}

function hasUnreadTranscript() {
  return transcriptElement.scrollHeight - transcriptElement.scrollTop - transcriptElement.clientHeight > 5;
}

function updateMoreButton() {
  moreButtonElement.hidden = !hasUnreadTranscript();
}

function positionAtEntry(entry) {
  if (!entry) {
    updateMoreButton();
    return;
  }
  const entryTop = entry.getBoundingClientRect().top - transcriptElement.getBoundingClientRect().top + transcriptElement.scrollTop;
  const maxScroll = Math.max(0, transcriptElement.scrollHeight - transcriptElement.clientHeight);
  transcriptElement.scrollTop = Math.min(entryTop, maxScroll);
  updateMoreButton();
}

function advancePage() {
  const lineHeight = Number.parseFloat(getComputedStyle(transcriptElement).lineHeight) || 0;
  transcriptElement.scrollTop = nextPageScroll({
    scrollTop: transcriptElement.scrollTop,
    clientHeight: transcriptElement.clientHeight,
    scrollHeight: transcriptElement.scrollHeight,
    lineHeight,
  });
  updateMoreButton();
}

function setStatus(text, kind = "normal") {
  statusLineElement.textContent = text;
  statusLineElement.dataset.kind = kind;
}

function appendEntry(text, kind = "output") {
  const entry = document.createElement("pre");
  entry.className = `entry entry-${kind}`;
  entry.textContent = text;
  transcriptElement.append(entry);
  return entry;
}

function appendSegment(segment) {
  if (!segment || typeof segment !== "object" || typeof segment.text !== "string") {
    return;
  }
  if (segment.kind === "narration") {
    return appendEntry(segment.text, "output");
  }
  const entry = document.createElement("article");
  entry.className = `entry entry-${segment.kind}`;

  if (segment.kind === "speech" && segment.speaker && typeof segment.speaker.name === "string") {
    const attribution = document.createElement("p");
    attribution.className = "segment-attribution";
    attribution.textContent = segment.speaker.name;
    const quote = document.createElement("blockquote");
    quote.className = "segment-speech";
    quote.textContent = segment.text;
    entry.append(attribution, quote);
  } else if (segment.kind === "action" && segment.actor && typeof segment.actor.name === "string") {
    entry.classList.add(`entry-action-${segment.grounding || "expressive"}`);
    entry.setAttribute("aria-label", `Stage direction by ${segment.actor.name}`);
    entry.textContent = `${segment.actor.name} — ${segment.text}`;
  } else {
    return;
  }

  transcriptElement.append(entry);
  return entry;
}

function renderTurn(payload) {
  let firstEntry = null;
  turnBlocks(payload).forEach((block) => {
    if (block.kind === "narration") {
      const entry = appendEntry(block.text, "output");
      if (!firstEntry) firstEntry = entry;
    } else {
      const entry = appendSegment(block);
      if (!firstEntry) firstEntry = entry;
    }
  });
  const complete = Boolean(payload?.story_complete || payload?.state?.story_complete);
  const marker = payload?.ending_marker || payload?.state?.ending_marker;
  if (complete && typeof marker === "string" && marker.length > 0) {
    appendEntry(marker, "ending");
    storyComplete = true;
    setStatus(marker);
  }
  setGameBreak(payload.game_break);
  updateMoreButton();
  return firstEntry;
}

function resetTranscript() {
  transcriptElement.replaceChildren();
  transcriptElement.scrollTop = 0;
  updateMoreButton();
}

async function apiRequest(path, payload) {
  if (!API_BASE_URL) {
    throw new Error("VITE_API_BASE_URL is not configured.");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : "Request failed.";
    throw new Error(detail);
  }
  return data;
}

async function apiGet(path) {
  if (!API_BASE_URL) {
    throw new Error("VITE_API_BASE_URL is not configured.");
  }

  const response = await fetch(`${API_BASE_URL}${path}`);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(typeof data.detail === "string" ? data.detail : "Service identity check failed.");
  }
  return data;
}

async function createSession() {
  commandHistory.clear();
  pendingClarification = null;
  commandInputElement.value = "";
  setBusy(true);
  setStatus("Creating session...");
  try {
    const identity = await apiGet("/api/v1/version");
    if (identity.api !== "v1" || identity.runtime !== "scene-v1" || identity.channel !== DEPLOYMENT_CHANNEL) {
      throw new Error("The story service is on a different deployment channel. Refresh and try again.");
    }
    const payload = await apiRequest("/api/v1/session", DEFAULT_SESSION_PAYLOAD);
    sessionId = payload.session_id;
    storyComplete = Boolean(payload.state?.story_complete || payload.story_complete);
    setStatus(`Scene ${payload.state.scene_id} • ${payload.state.phase.replaceAll("_", " ")}`);
    resetTranscript();
    const openingEntry = renderOpening(payload.opening);
    if (storyComplete) {
      const marker = payload.state?.ending_marker || payload.ending_marker;
      if (typeof marker === "string" && marker.length > 0) {
        appendEntry(marker, "ending");
        setStatus(marker);
      }
    }
    setGameBreak(null);
    positionAtEntry(openingEntry);
  } catch (error) {
    sessionId = "";
    setStatus(error instanceof Error ? error.message : "Session creation failed.", "error");
  } finally {
    setBusy(false);
    if (!storyComplete) commandInputElement.focus();
  }
}

function renderOpening(opening) {
  if (!opening || typeof opening !== "object") {
    return null;
  }
  return appendEntry(opening.text, "output");
}

async function runCommand(command, echoInput = true) {
  if (!sessionId) {
    throw new Error("No session available.");
  }

  let commandEntry = null;
  if (echoInput) {
    commandEntry = appendEntry(command, "input");
    positionAtEntry(commandEntry);
  }
  setBusy(true);
  setStatus("Awaiting reply...");
  try {
    const payload = await apiRequest("/api/v1/turn", turnRequestBody(sessionId, command, pendingClarification));
    pendingClarification = nextPending(payload);
    renderTurn(payload);
    positionAtEntry(commandEntry);
    setStatus(`Scene ${payload.state.scene_id} • ${payload.state.phase.replaceAll("_", " ")}`);
  } catch (error) {
    pendingClarification = null;
    appendEntry(error instanceof Error ? error.message : "Command failed.", "system");
    positionAtEntry(commandEntry);
    setStatus(error instanceof Error ? error.message : "Command failed.", "error");
  } finally {
    setBusy(false);
    if (!storyComplete) commandInputElement.focus();
  }
}

async function resolveGameBreak(decision) {
  if (!sessionId || !pendingGameBreak || busy) {
    return;
  }
  setBusy(true);
  try {
    const payload = await apiRequest("/api/v1/game-break", {
      session_id: sessionId,
      warning_id: pendingGameBreak.warning_id,
      decision,
    });
    const firstEntry = renderTurn(payload);
    positionAtEntry(firstEntry);
    setStatus(`Scene ${payload.state.scene_id} • ${payload.state.phase.replaceAll("_", " ")}`);
  } catch (error) {
    pendingClarification = null;
    setStatus(error instanceof Error ? error.message : "Could not resolve the warning.", "error");
  } finally {
    setBusy(false);
    if (!storyComplete) commandInputElement.focus();
  }
}

commandFormElement.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (busy) {
    return;
  }

  const command = commandInputElement.value.trim();
  if (!command) {
    return;
  }

  commandInputElement.value = "";
  commandHistory.record(command);
  await runCommand(command);
});

newGameButtonElement.addEventListener("click", async () => {
  if (busy) {
    return;
  }
  await createSession();
});

proceedButtonElement.addEventListener("click", () => resolveGameBreak("proceed"));
returnToSceneButtonElement.addEventListener("click", () => resolveGameBreak("return_to_scene"));

transcriptElement.addEventListener("scroll", updateMoreButton);
moreButtonElement.addEventListener("click", () => {
  advancePage();
  commandInputElement.focus();
});

window.addEventListener("resize", updateMoreButton);
window.addEventListener("keydown", (event) => {
  const focusedButton = event.target instanceof Element ? event.target.closest("button") : null;
  if (focusedButton && focusedButton !== moreButtonElement) {
    return;
  }
  if (moreButtonElement.hidden) {
    if (event.target !== commandInputElement || (event.key !== "ArrowUp" && event.key !== "ArrowDown")) {
      return;
    }
    event.preventDefault();
    commandInputElement.value = commandHistory.navigate(event.key === "ArrowUp" ? -1 : 1, commandInputElement.value);
    commandInputElement.setSelectionRange(commandInputElement.value.length, commandInputElement.value.length);
    return;
  }
  if (event.ctrlKey || event.altKey || event.metaKey || event.key === "Shift" || event.key === "Tab") {
    return;
  }
  event.preventDefault();
  advancePage();
});

createSession();
