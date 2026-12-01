import { SocialChatMessage } from "@apollon/schemas";
import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useRef, useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  addGroupMember,
  getChatMessages,
  getSocialWsUrl,
  sendChatMessage,
} from "../services/brainClient";
import { useAuthStore } from "../store/authStore";
import { getMonochromeTheme } from "../theme/tokens";

export default function SocialChatRoomScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const { id, title, groupId } = useLocalSearchParams<{
    id: string;
    title?: string;
    groupId?: string;
  }>();
  const { user } = useAuthStore();

  const [messages, setMessages] = useState<SocialChatMessage[]>([]);
  const [body, setBody] = useState("");
  const [inviteId, setInviteId] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [wsStatus, setWsStatus] = useState<"connected" | "reconnecting" | "offline">(
    "reconnecting"
  );
  const wsRef = useRef<WebSocket | null>(null);
  const pendingOutboxRef = useRef<string[]>([]);

  useEffect(() => {
    if (!id) {
      return;
    }
    let cancelled = false;
    let reconnectAttempt = 0;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

    const loadHistory = () => {
      getChatMessages(id)
        .then((items) => {
          if (!cancelled) {
            setMessages(items);
          }
        })
        .catch((err: unknown) => {
          if (!cancelled) {
            setStatusMsg(err instanceof Error ? err.message : "Failed to load chat");
          }
        });
    };

    loadHistory();

    const connectSocket = () => {
      if (cancelled) {
        return;
      }
      const wsUrl = getSocialWsUrl();
      if (!wsUrl || typeof WebSocket === "undefined") {
        setWsStatus("offline");
        return;
      }
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        if (cancelled) {
          ws.close();
          return;
        }
        reconnectAttempt = 0;
        setWsStatus("connected");
        const queued = [...pendingOutboxRef.current];
        pendingOutboxRef.current = [];
        for (const text of queued) {
          ws.send(JSON.stringify({ type: "send_message", chat_id: id, body: text }));
        }
        ws.send(JSON.stringify({ type: "mark_read", chat_id: id }));
        loadHistory();
      };

      ws.onmessage = (ev) => {
        try {
          const frame = JSON.parse(String(ev.data)) as {
            type?: string;
            message?: SocialChatMessage;
          };
          if (frame.type === "chat_message" && frame.message && frame.message.chat_id === id) {
            setMessages((prev) =>
              prev.some((m) => m.id === frame.message!.id) ? prev : [...prev, frame.message!]
            );
          }
        } catch {
          // Ignore invalid socket frames.
        }
      };

      ws.onclose = () => {
        wsRef.current = null;
        if (cancelled) {
          return;
        }
        setWsStatus("reconnecting");
        const delayMs = Math.min(15_000, 1_500 * Math.pow(2, reconnectAttempt));
        reconnectAttempt += 1;
        reconnectTimer = setTimeout(connectSocket, delayMs);
      };

      ws.onerror = () => {
        setWsStatus("offline");
      };
    };

    connectSocket();

    return () => {
      cancelled = true;
      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
      }
      wsRef.current?.close();
      wsRef.current = null;
    };
  }, [id]);

  const handleSend = async () => {
    if (!id || !body.trim()) {
      return;
    }
    const text = body.trim();
    setBody("");
    setStatusMsg(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "send_message", chat_id: id, body: text }));
      return;
    }
    try {
      const created = await sendChatMessage(id, text);
      setMessages((prev) => (prev.some((m) => m.id === created.id) ? prev : [...prev, created]));
    } catch {
      pendingOutboxRef.current.push(text);
      setWsStatus("offline");
      setStatusMsg("Offline — message queued and will send automatically when reconnected.");
    }
  };

  const handleInvite = async () => {
    if (!groupId || !inviteId.trim()) {
      return;
    }
    setStatusMsg(null);
    try {
      const res = await addGroupMember(groupId, inviteId.trim());
      setInviteId("");
      setStatusMsg(`Member added (${res.member_count}/200).`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Could not invite user");
    }
  };

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <View style={[styles.topBar, { borderBottomColor: theme.border }]}>
        <Pressable
          accessibilityRole="button"
          onPress={() => router.back()}
          style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
        >
          <Text style={[styles.backText, { color: theme.textPrimary }]}>← Social</Text>
        </Pressable>
        <Text numberOfLines={1} style={[styles.title, { color: theme.textPrimary }]}>
          {title || "Conversation"}
        </Text>
        <Text
          style={[
            styles.wsBadge,
            {
              color:
                wsStatus === "connected"
                  ? theme.statusSuccess
                  : wsStatus === "reconnecting"
                    ? theme.statusWarning
                    : theme.statusError,
            },
          ]}
        >
          {wsStatus === "connected" ? "Live" : wsStatus === "reconnecting" ? "Sync..." : "Offline"}
        </Text>
      </View>

      {groupId ? (
        <View style={[styles.inviteBar, { borderBottomColor: theme.border, backgroundColor: theme.surface }]}>
          <TextInput
            value={inviteId}
            onChangeText={setInviteId}
            placeholder="Invite member by User ID (cap 200)"
            placeholderTextColor={theme.textMuted}
            style={[styles.inviteInput, { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border }]}
          />
          <Pressable
            accessibilityRole="button"
            onPress={() => {
              void handleInvite();
            }}
            style={[styles.inviteBtn, { backgroundColor: theme.buttonFill }]}
          >
            <Text style={[styles.inviteBtnText, { color: theme.buttonText }]}>Add</Text>
          </Pressable>
        </View>
      ) : null}

      {statusMsg ? (
        <Text style={[styles.statusLine, { color: theme.textSecondary }]}>{statusMsg}</Text>
      ) : null}

      <KeyboardAvoidingView style={styles.flex} behavior={Platform.OS === "ios" ? "padding" : undefined}>
        <ScrollView contentContainerStyle={styles.msgList}>
          {messages.map((m) => {
            const mine = user?.id === m.sender_id;
            return (
              <View
                key={m.id}
                style={[
                  styles.msgCard,
                  {
                    alignSelf: mine ? "flex-end" : "flex-start",
                    backgroundColor: mine ? theme.buttonFill : theme.surface,
                    borderColor: theme.border,
                  },
                ]}
              >
                <Text style={[styles.sender, { color: mine ? theme.buttonText : theme.textMuted }]}>
                  @{m.sender_username} · {m.delivery_status}
                </Text>
                <Text style={[styles.msgBody, { color: mine ? theme.buttonText : theme.textPrimary }]}>
                  {m.body}
                </Text>
                {m.shared_session_id ? (
                  <Pressable
                    accessibilityRole="button"
                    onPress={() =>
                      router.push({
                        pathname: "/shared_session",
                        params: { id: m.shared_session_id! },
                      })
                    }
                    style={[styles.openShareBtn, { borderColor: theme.statusSuccess }]}
                  >
                    <Text style={[styles.openShareText, { color: theme.statusSuccess }]}>
                      Explore Shared Learning Session →
                    </Text>
                  </Pressable>
                ) : null}
              </View>
            );
          })}
        </ScrollView>

        <View style={[styles.dock, { borderTopColor: theme.border }]}>
          <TextInput
            value={body}
            onChangeText={setBody}
            placeholder="Write a message..."
            placeholderTextColor={theme.textMuted}
            style={[styles.input, { color: theme.textPrimary, backgroundColor: theme.surface, borderColor: theme.border }]}
          />
          <Pressable
            accessibilityRole="button"
            onPress={() => {
              void handleSend();
            }}
            style={[styles.sendBtn, { backgroundColor: theme.buttonFill }]}
          >
            <Text style={[styles.sendText, { color: theme.buttonText }]}>Send</Text>
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  safeArea: { flex: 1 },
  topBar: { flexDirection: "row", alignItems: "center", gap: 12, padding: 12, borderBottomWidth: 1 },
  backBtn: { minHeight: 44, paddingHorizontal: 12, borderWidth: 1, borderRadius: 10, justifyContent: "center" },
  backText: { fontSize: 13, fontWeight: "700" },
  title: { flex: 1, fontSize: 17, fontWeight: "800" },
  wsBadge: { fontSize: 11, fontWeight: "700", textTransform: "uppercase" },
  inviteBar: { flexDirection: "row", padding: 10, gap: 8, borderBottomWidth: 1 },
  inviteInput: { flex: 1, minHeight: 44, borderWidth: 1, borderRadius: 8, paddingHorizontal: 10, fontSize: 13 },
  inviteBtn: { minHeight: 44, paddingHorizontal: 14, borderRadius: 8, justifyContent: "center" },
  inviteBtnText: { fontSize: 13, fontWeight: "700" },
  statusLine: { fontSize: 12, paddingHorizontal: 14, paddingTop: 6 },
  msgList: { padding: 14, gap: 10 },
  msgCard: { maxWidth: "85%", borderWidth: 1, borderRadius: 12, padding: 12, gap: 4 },
  sender: { fontSize: 11, fontWeight: "700" },
  msgBody: { fontSize: 14, lineHeight: 20 },
  openShareBtn: { minHeight: 38, borderWidth: 1, borderRadius: 8, paddingHorizontal: 10, justifyContent: "center", marginTop: 4 },
  openShareText: { fontSize: 12, fontWeight: "700" },
  dock: { flexDirection: "row", padding: 12, gap: 8, borderTopWidth: 1, alignItems: "center" },
  input: { flex: 1, minHeight: 44, borderWidth: 1, borderRadius: 10, paddingHorizontal: 12, fontSize: 14 },
  sendBtn: { minHeight: 44, paddingHorizontal: 16, borderRadius: 10, justifyContent: "center" },
  sendText: { fontSize: 14, fontWeight: "700" },
});
