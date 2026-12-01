import {
  AssessmentEvaluationResult,
  AssessmentSubmissionRequest,
  AttachmentMetadata,
  AuthTokenResponse,
  AuthUserSummary,
  ChatRoomSummary,
  ChatStreamDeltaEvent,
  ChatStreamErrorEvent,
  ChatStreamFinalEvent,
  ChatStreamMetaEvent,
  ChatStreamStatusEvent,
  ChatTurnRequest,
  CognitiveProfile,
  ConversationDetail,
  ConversationSummary,
  HealthRoundtripResponse,
  LearningMode,
  SharedSessionNotification,
  SharedSessionView,
  SimulationPipelineRequest,
  SimulationPipelineResponse,
  SocialChatMessage,
  SocialPrivacySettings,
  SocialProfileView,
  SpeechToTextResponse,
  isHealthRoundtripResponse,
  validateDualChannelResponse,
} from "@apollon/schemas";

import { authStore } from "../store/authStore";
import { setNetworkOffline } from "../store/sessionCache";

const DEFAULT_API_URL = "http://127.0.0.1:8000";
const REQUEST_TIMEOUT_MS = 20_000;

export function getApiBaseUrl(): string {
  const configured = process.env.EXPO_PUBLIC_API_URL?.trim();
  if (configured && configured.length > 0) {
    return configured.replace(/\/+$/, "");
  }
  return DEFAULT_API_URL;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const token = authStore.getState().token;
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  let response: Response;
  try {
    response = await fetch(`${getApiBaseUrl()}${path}`, {
      ...init,
      signal: init?.signal ?? controller.signal,
      headers: {
        Accept: "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(init?.body && !(init.body instanceof FormData)
          ? { "Content-Type": "application/json" }
          : {}),
        ...(init?.headers ?? {}),
      },
    });
  } catch (err) {
    clearTimeout(timeoutId);
    if ((err as Error)?.name === "AbortError") {
      setNetworkOffline(true);
      throw new Error("Request timed out while contacting APOLLON Brain.");
    }
    setNetworkOffline(true);
    throw err;
  }
  clearTimeout(timeoutId);

  if (!response.ok) {
    if (response.status >= 502) {
      setNetworkOffline(true);
    }
    let detail = `HTTP ${response.status}`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody?.detail) {
        detail = errBody.detail;
      }
    } catch {
      // Ignore parse failure on non-JSON errors.
    }
    throw new Error(detail);
  }
  setNetworkOffline(false);
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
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

export function listConversations(query = ""): Promise<ConversationSummary[]> {
  const qs = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
  return requestJson<ConversationSummary[]>(`/api/v1/conversations${qs}`);
}

export function createConversation(payload: {
  title?: string;
  mode: LearningMode;
  visuals_enabled?: boolean;
  declared_level?: string | null;
}): Promise<ConversationDetail> {
  return requestJson<ConversationDetail>("/api/v1/conversations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getConversation(conversationId: string): Promise<ConversationDetail> {
  return requestJson<ConversationDetail>(`/api/v1/conversations/${conversationId}`);
}

export function updateConversation(
  conversationId: string,
  payload: {
    title?: string;
    mode?: LearningMode;
    visuals_enabled?: boolean;
    declared_level?: string | null;
  }
): Promise<ConversationSummary> {
  return requestJson<ConversationSummary>(`/api/v1/conversations/${conversationId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deleteConversation(conversationId: string): Promise<void> {
  return requestJson<void>(`/api/v1/conversations/${conversationId}`, {
    method: "DELETE",
  });
}

export interface UploadableAsset {
  uri: string;
  name: string;
  mimeType: string;
  webFile?: File;
}

export async function uploadAttachment(asset: UploadableAsset): Promise<AttachmentMetadata> {
  const form = new FormData();
  if (asset.webFile) {
    form.append("file", asset.webFile, asset.name);
  } else {
    form.append("file", {
      uri: asset.uri,
      name: asset.name,
      type: asset.mimeType,
    } as unknown as Blob);
  }

  return requestJson<AttachmentMetadata>("/api/v1/assets/upload", {
    method: "POST",
    body: form,
  });
}

export function listCognitiveProfiles(): Promise<CognitiveProfile[]> {
  return requestJson<CognitiveProfile[]>("/api/v1/profiles/cognitive");
}

export function deleteCognitiveProfile(subject: string): Promise<void> {
  return requestJson<void>(`/api/v1/profiles/cognitive/${encodeURIComponent(subject)}`, {
    method: "DELETE",
  });
}

export function submitAssessment(
  payload: AssessmentSubmissionRequest
): Promise<AssessmentEvaluationResult> {
  return requestJson<AssessmentEvaluationResult>("/api/v1/assessments/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function transcribeVoiceAudio(asset: UploadableAsset): Promise<SpeechToTextResponse> {
  const form = new FormData();
  if (asset.webFile) {
    form.append("file", asset.webFile, asset.name);
  } else {
    form.append("file", {
      uri: asset.uri,
      name: asset.name,
      type: asset.mimeType,
    } as unknown as Blob);
  }
  return requestJson<SpeechToTextResponse>("/api/v1/voice/transcribe", {
    method: "POST",
    body: form,
  });
}

export function listSimulationExamples(): Promise<SimulationPipelineResponse[]> {
  return requestJson<SimulationPipelineResponse[]>("/api/v1/simulations/examples");
}

export function computeSimulation(
  payload: SimulationPipelineRequest
): Promise<SimulationPipelineResponse> {
  return requestJson<SimulationPipelineResponse>("/api/v1/simulations/compute", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// --- Phase 6 Auth, Social & Session Sharing APIs ---

export function registerUser(payload: {
  username: string;
  email: string;
  password: string;
  display_name: string;
  academic_status?: string;
}): Promise<AuthTokenResponse> {
  return requestJson<AuthTokenResponse>("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginUser(payload: {
  username_or_email: string;
  password: string;
}): Promise<AuthTokenResponse> {
  return requestJson<AuthTokenResponse>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getMe(): Promise<AuthUserSummary> {
  return requestJson<AuthUserSummary>("/api/v1/auth/me");
}

export function searchSocialUsers(query: string): Promise<SocialProfileView[]> {
  return requestJson<SocialProfileView[]>(
    `/api/v1/social/users/search?q=${encodeURIComponent(query)}`
  );
}

export function getSocialProfile(usernameOrId: string): Promise<SocialProfileView> {
  return requestJson<SocialProfileView>(
    `/api/v1/social/profiles/${encodeURIComponent(usernameOrId)}`
  );
}

export function updateMyProfile(payload: {
  display_name?: string;
  bio?: string;
  description?: string;
  academic_status?: string;
  educational_interests?: string[];
  research_interests?: string[];
  privacy_settings?: SocialPrivacySettings;
}): Promise<SocialProfileView> {
  return requestJson<SocialProfileView>("/api/v1/social/profiles/me", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function followUser(userId: string): Promise<SocialProfileView> {
  return requestJson<SocialProfileView>(`/api/v1/social/follow/${encodeURIComponent(userId)}`, {
    method: "POST",
  });
}

export function unfollowUser(userId: string): Promise<SocialProfileView> {
  return requestJson<SocialProfileView>(`/api/v1/social/follow/${encodeURIComponent(userId)}`, {
    method: "DELETE",
  });
}

export function listSocialChats(): Promise<ChatRoomSummary[]> {
  return requestJson<ChatRoomSummary[]>("/api/v1/social/chats");
}

export function openDirectChat(targetUserId: string): Promise<ChatRoomSummary> {
  return requestJson<ChatRoomSummary>("/api/v1/social/chats/direct", {
    method: "POST",
    body: JSON.stringify({ target_user_id: targetUserId }),
  });
}

export function createSocialGroup(payload: {
  name: string;
  description: string;
  member_ids: string[];
}): Promise<ChatRoomSummary> {
  return requestJson<ChatRoomSummary>("/api/v1/social/groups", {
    method: "POST",
    body: JSON.stringify({ ...payload, max_members: 200 }),
  });
}

export function addGroupMember(groupId: string, userId: string): Promise<{ member_count: number }> {
  return requestJson<{ member_count: number }>(
    `/api/v1/social/groups/${encodeURIComponent(groupId)}/members`,
    {
      method: "POST",
      body: JSON.stringify({ user_id: userId }),
    }
  );
}

export function getChatMessages(chatId: string): Promise<SocialChatMessage[]> {
  return requestJson<SocialChatMessage[]>(
    `/api/v1/social/chats/${encodeURIComponent(chatId)}/messages`
  );
}

export function sendChatMessage(chatId: string, body: string): Promise<SocialChatMessage> {
  return requestJson<SocialChatMessage>(
    `/api/v1/social/chats/${encodeURIComponent(chatId)}/messages`,
    {
      method: "POST",
      body: JSON.stringify({ body }),
    }
  );
}

export function shareLearningSession(payload: {
  conversation_id: string;
  target_chat_id: string;
  confirmed: boolean;
}): Promise<SharedSessionView> {
  return requestJson<SharedSessionView>("/api/v1/share/sessions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listSharedNotifications(): Promise<SharedSessionNotification[]> {
  return requestJson<SharedSessionNotification[]>("/api/v1/share/notifications");
}

export function getSharedSession(sharedSessionId: string): Promise<SharedSessionView> {
  return requestJson<SharedSessionView>(
    `/api/v1/share/sessions/${encodeURIComponent(sharedSessionId)}`
  );
}

export function getSocialWsUrl(): string | null {
  const token = authStore.getState().token;
  if (!token) {
    return null;
  }
  const base = getApiBaseUrl().replace(/^http/, "ws");
  return `${base}/ws/social?token=${encodeURIComponent(token)}`;
}

export interface StreamHandlers {
  onMeta?: (meta: ChatStreamMetaEvent) => void;
  onStatus?: (status: ChatStreamStatusEvent) => void;
  onDelta?: (delta: ChatStreamDeltaEvent) => void;
  onFinal: (finalPayload: ChatStreamFinalEvent) => void;
  onError?: (err: Error) => void;
}

function dispatchSseBlock(rawBlock: string, handlers: StreamHandlers): void {
  const trimmed = rawBlock.trim();
  if (!trimmed) {
    return;
  }
  let eventName = "message";
  const dataLines: string[] = [];
  for (const line of trimmed.split(/\r?\n/)) {
    if (line.startsWith("event:")) {
      eventName = line.slice(6).trim();
    } else if (line.startsWith("data:")) {
      dataLines.push(line.slice(5).trim());
    }
  }
  if (dataLines.length === 0) {
    return;
  }
  const parsed = JSON.parse(dataLines.join("\n")) as unknown;
  if (eventName === "meta") {
    handlers.onMeta?.(parsed as ChatStreamMetaEvent);
  } else if (eventName === "status") {
    handlers.onStatus?.(parsed as ChatStreamStatusEvent);
  } else if (eventName === "delta") {
    handlers.onDelta?.(parsed as ChatStreamDeltaEvent);
  } else if (eventName === "final") {
    const payload = parsed as ChatStreamFinalEvent;
    const validation = validateDualChannelResponse(payload.response);
    if (!validation.ok) {
      throw new Error(`Invalid DualChannelResponse: ${validation.errors.join("; ")}`);
    }
    handlers.onFinal(payload);
  } else if (eventName === "error") {
    const errPayload = parsed as ChatStreamErrorEvent;
    throw new Error(errPayload.message || "Streaming error");
  }
}

export async function streamChatTurn(
  request: ChatTurnRequest,
  handlers: StreamHandlers,
  signal?: AbortSignal
): Promise<void> {
  const token = authStore.getState().token;
  let response: Response;
  try {
    response = await fetch(`${getApiBaseUrl()}/api/v1/chat/stream`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "text/event-stream",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(request),
      signal,
    });
  } catch (err) {
    if ((err as Error)?.name !== "AbortError") {
      setNetworkOffline(true);
    }
    throw err;
  }

  if (!response.ok) {
    if (response.status >= 502) {
      setNetworkOffline(true);
    }
    let detail = `HTTP ${response.status}`;
    try {
      const errBody = (await response.json()) as { detail?: string };
      if (errBody?.detail) {
        detail = errBody.detail;
      }
    } catch {
      // Ignore parse failure.
    }
    const err = new Error(detail);
    handlers.onError?.(err);
    throw err;
  }
  setNetworkOffline(false);

  const reader = response.body?.getReader();
  if (!reader) {
    const fullText = await response.text();
    for (const block of fullText.split(/\r?\n\r?\n/)) {
      dispatchSseBlock(block, handlers);
    }
    return;
  }

  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split(/\r?\n\r?\n/);
    buffer = parts.pop() ?? "";
    for (const part of parts) {
      dispatchSseBlock(part, handlers);
    }
  }
  if (buffer.trim()) {
    dispatchSseBlock(buffer, handlers);
  }
}
