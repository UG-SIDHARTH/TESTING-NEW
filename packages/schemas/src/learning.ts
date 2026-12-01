import type { BackendStrategy, DualChannelResponse, LearningMode } from "./dualChannel.ts";
import type { InterruptContext } from "./education.ts";

export type InputType = "text" | "voice" | "image" | "document";

export interface AttachmentMetadata {
  asset_id: string;
  filename: string;
  mime_type: string;
  byte_size: number;
  kind: "upload_image" | "upload_doc" | "audio";
}

export interface ConversationSummary {
  id: string;
  title: string;
  mode: LearningMode;
  subject: string | null;
  visuals_enabled: boolean;
  declared_level: string | null;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface MessageRecord {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  raw_text: string;
  input_type: InputType;
  dual_channel: DualChannelResponse | null;
  attachments: AttachmentMetadata[];
  created_at: string;
}

export interface ConversationDetail extends ConversationSummary {
  messages: MessageRecord[];
}

export interface ChatTurnRequest {
  conversation_id?: string | null;
  mode: LearningMode;
  message_text: string;
  input_type: InputType;
  visuals_enabled: boolean;
  declared_level?: string | null;
  attachment_ids: string[];
  interrupt_context?: InterruptContext | null;
}

export interface ChatStreamMetaEvent {
  conversation_id: string;
  mode: LearningMode;
  strategy: BackendStrategy;
  title: string;
}

export interface ChatStreamStatusEvent {
  stage: string;
  detail: string;
}

export interface ChatStreamDeltaEvent {
  text_chunk: string;
}

export interface ChatStreamFinalEvent {
  conversation: ConversationSummary;
  user_message: MessageRecord;
  assistant_message: MessageRecord;
  response: DualChannelResponse;
}

export interface ChatStreamErrorEvent {
  message: string;
}
