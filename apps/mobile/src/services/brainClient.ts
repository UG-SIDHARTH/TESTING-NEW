import {
  HealthRoundtripResponse,
  isHealthRoundtripResponse,
} from "@apollon/schemas";

const DEFAULT_API_URL = "http://127.0.0.1:8000";

export function getApiBaseUrl(): string {
  const configured = process.env.EXPO_PUBLIC_API_URL?.trim();
  if (configured && configured.length > 0) {
    return configured.replace(/\/+$/, "");
  }
  return DEFAULT_API_URL;
}

export async function fetchHealthRoundtrip(
  echo: string,
  baseUrl: string = getApiBaseUrl()
): Promise<HealthRoundtripResponse> {
  const sanitizedEcho = echo.trim() || "apollon-phase1";
  const url = `${baseUrl}/api/v1/health/roundtrip?echo=${encodeURIComponent(sanitizedEcho)}`;

  const response = await fetch(url, {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  if (!response.ok) {
    throw new Error(`Backend responded with HTTP ${response.status}`);
  }

  const data: unknown = await response.json();
  if (!isHealthRoundtripResponse(data)) {
    throw new Error("Backend response failed HealthRoundtripResponse contract validation");
  }
  return data;
}
