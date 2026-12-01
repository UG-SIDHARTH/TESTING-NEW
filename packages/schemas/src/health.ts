export interface HealthDatabaseStatus {
  dialect: string;
  connected: boolean;
  tables_count: number;
}

export interface HealthRoundtripResponse {
  status: "ok" | "degraded" | "error";
  service: string;
  environment: string;
  database: HealthDatabaseStatus;
  alembic_revision: string | null;
  schema_contract_version: string;
  timestamp_utc: string;
  roundtrip_echo: string;
  checks: Record<string, boolean>;
}

export function isHealthRoundtripResponse(payload: unknown): payload is HealthRoundtripResponse {
  if (!payload || typeof payload !== "object") {
    return false;
  }
  const obj = payload as Record<string, unknown>;
  const db = obj.database as Record<string, unknown> | undefined;
  return (
    (obj.status === "ok" || obj.status === "degraded" || obj.status === "error") &&
    typeof obj.service === "string" &&
    typeof obj.environment === "string" &&
    typeof obj.schema_contract_version === "string" &&
    typeof obj.roundtrip_echo === "string" &&
    !!db &&
    typeof db.dialect === "string" &&
    typeof db.connected === "boolean" &&
    typeof db.tables_count === "number"
  );
}
