export interface AuthUserSummary {
  id: string;
  username: string;
  email: string;
  display_name: string;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: "bearer";
  user: AuthUserSummary;
}

export interface SocialPrivacySettings {
  discoverable: boolean;
  allow_messages_from: "everyone" | "followers";
  allow_session_shares: boolean;
}

export interface SocialProfileView {
  user_id: string;
  username: string;
  display_name: string;
  avatar_url: string | null;
  bio: string;
  description: string;
  academic_status: string;
  educational_interests: string[];
  research_interests: string[];
  followers_count: number;
  following_count: number;
  is_following: boolean;
  privacy_settings: SocialPrivacySettings;
}

export interface ChatRoomSummary {
  id: string;
  type: "direct" | "group";
  title: string;
  group_id: string | null;
  member_count: number;
  max_members: number | null;
  last_message_preview: string | null;
  last_message_at: string | null;
}

export interface SocialChatMessage {
  id: string;
  chat_id: string;
  sender_id: string;
  sender_username: string;
  message_type: "text" | "attachment" | "shared_session";
  body: string;
  attachment_asset_id: string | null;
  shared_session_id: string | null;
  delivery_status: "sent" | "delivered" | "read";
  created_at: string;
}

export interface SharedSessionNotification {
  shared_session_id: string;
  title: string;
  owner_username: string;
  target_chat_id: string;
  notified_at: string;
  opened_at: string | null;
}

export interface SharedSessionView {
  id: string;
  source_conversation_id: string;
  owner_username: string;
  read_only: true;
  created_at: string;
  snapshot: Record<string, unknown>;
}
