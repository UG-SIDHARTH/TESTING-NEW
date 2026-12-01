import assert from "node:assert/strict";
import test from "node:test";

import {
  MODE_STRATEGY_MAP,
  isHealthRoundtripResponse,
  validateDualChannelResponse,
} from "../../../../packages/schemas/src/index.ts";

test("mode to backend strategy mapping matches spec", () => {
  assert.deepEqual(MODE_STRATEGY_MAP, {
    masterclass: "STUDY",
    quick: "INSTANT",
    theory: "ASK",
    direct: "STUDY",
  });
});

test("health roundtrip type guard validates expected payload", () => {
  assert.equal(
    isHealthRoundtripResponse({
      status: "ok",
      service: "APOLLON Brain",
      environment: "development",
      database: { dialect: "sqlite", connected: true, tables_count: 14 },
      alembic_revision: "0001_initial_schema",
      schema_contract_version: "1.0.0",
      timestamp_utc: "2026-12-01T10:00:00Z",
      roundtrip_echo: "ok",
      checks: { api_reachable: true },
    }),
    true
  );
  assert.equal(isHealthRoundtripResponse({ status: "ok" }), false);
});

test("dual channel validator rejects raw LaTeX inside voice_script", () => {
  const invalid = validateDualChannelResponse({
    schema_version: "1.0.0",
    response_id: "r1",
    conversation_id: "c1",
    message_id: "m1",
    mode: "quick",
    strategy: "INSTANT",
    voice_script: {
      text: "The result is $$\\frac{a}{b}$$.",
      segments: [],
      estimated_duration_sec: 2,
    },
    visual_workspace: { blocks: [], citations: [] },
    metadata: {
      organs_used: [],
      verification_status: "conceptual",
      disagreement_reconciled: false,
      reconciliation_notes: [],
      degraded_components: [],
      mocked_providers: [],
      cached: false,
      latency_ms: 1,
    },
  });
  assert.equal(invalid.ok, false);
});
