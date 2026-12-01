import assert from "node:assert/strict";
import test from "node:test";

import {
  clearCachedSessionSnapshot,
  isNetworkOrOutageError,
  readCachedSessionSnapshot,
  setNetworkOffline,
  getNetworkOffline,
  writeCachedSessionSnapshot,
} from "./sessionCache.ts";

test("sessionCache persists and restores active conversation and unsent draft across reload", () => {
  clearCachedSessionSnapshot();
  writeCachedSessionSnapshot({
    activeConvId: "conv-interrupted-42",
    mode: "masterclass",
    visualsEnabled: true,
    declaredLevel: "University",
    messages: [
      {
        id: "m-1",
        conversation_id: "conv-interrupted-42",
        role: "user",
        raw_text: "Explain Hohmann transfer orbital phasing",
        input_type: "text",
        dual_channel: null,
        attachments: [],
        created_at: "2026-12-01T11:00:00Z",
      },
    ],
    draftText: "Unsent follow-up question before app interruption",
  });

  const restored = readCachedSessionSnapshot();
  assert.equal(restored.activeConvId, "conv-interrupted-42");
  assert.equal(restored.mode, "masterclass");
  assert.equal(restored.messages.length, 1);
  assert.equal(restored.draftText, "Unsent follow-up question before app interruption");
});

test("network outage detection classifies fetch failures and updates offline flag", () => {
  assert.equal(isNetworkOrOutageError(new TypeError("Failed to fetch")), true);
  assert.equal(isNetworkOrOutageError(new Error("Request timed out")), true);
  assert.equal(isNetworkOrOutageError(new Error("Invalid password")), false);

  setNetworkOffline(true);
  assert.equal(getNetworkOffline(), true);
  setNetworkOffline(false);
  assert.equal(getNetworkOffline(), false);
});
