import {
  ChatRoomSummary,
  SharedSessionNotification,
  SocialProfileView,
} from "@apollon/schemas";
import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
  Modal,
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
  createSocialGroup,
  listSharedNotifications,
  listSocialChats,
  searchSocialUsers,
} from "../services/brainClient";
import { useAuthStore } from "../store/authStore";
import { getMonochromeTheme } from "../theme/tokens";

export default function SocialHubScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const { user, token } = useAuthStore();

  const [chats, setChats] = useState<ChatRoomSummary[]>([]);
  const [notifications, setNotifications] = useState<SharedSessionNotification[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<SocialProfileView[]>([]);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [groupModalOpen, setGroupModalOpen] = useState(false);
  const [groupName, setGroupName] = useState("");
  const [groupDesc, setGroupDesc] = useState("");

  const loadHub = useCallback(async () => {
    if (!token) {
      return;
    }
    setLoading(true);
    setErrorMsg(null);
    try {
      const [chatList, notifs] = await Promise.all([
        listSocialChats(),
        listSharedNotifications(),
      ]);
      setChats(chatList);
      setNotifications(notifs);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load social hub");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (!token) {
      return;
    }
    let cancelled = false;
    Promise.all([listSocialChats(), listSharedNotifications()])
      .then(([chatList, notifs]) => {
        if (!cancelled) {
          setChats(chatList);
          setNotifications(notifs);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setErrorMsg(err instanceof Error ? err.message : "Failed to load social hub");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [token]);

  const handleSearch = async (text: string) => {
    setSearchQuery(text);
    if (!token || !text.trim()) {
      setSearchResults([]);
      return;
    }
    try {
      const found = await searchSocialUsers(text.trim());
      setSearchResults(found);
    } catch {
      setSearchResults([]);
    }
  };

  const handleCreateGroup = async () => {
    if (!groupName.trim()) {
      return;
    }
    try {
      const created = await createSocialGroup({
        name: groupName.trim(),
        description: groupDesc.trim(),
        member_ids: [],
      });
      setGroupModalOpen(false);
      setGroupName("");
      setGroupDesc("");
      await loadHub();
      router.push({ pathname: "/chat_room", params: { id: created.id, title: created.title } });
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not create group");
    }
  };

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
        <View style={styles.container}>
          <View style={styles.header}>
            <Pressable
              accessibilityRole="button"
              onPress={() => router.back()}
              style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.backText, { color: theme.textPrimary }]}>← AI Tutor</Text>
            </Pressable>
            <Text style={[styles.title, { color: theme.textPrimary }]}>Academic Social</Text>
            <Pressable
              accessibilityRole="button"
              onPress={() => router.push("/auth")}
              style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.backText, { color: theme.textPrimary }]}>
                {user ? `@${user.username}` : "Sign In"}
              </Text>
            </Pressable>
          </View>

          {!token ? (
            <View style={[styles.emptyBox, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <Text style={[styles.emptyTitle, { color: theme.textPrimary }]}>
                Sign In for Academic Collaboration
              </Text>
              <Text style={[styles.emptyDesc, { color: theme.textSecondary }]}>
                Register or sign in to search researchers by username or ID, follow peers,
                join 200-member study groups, and share complete interactive learning sessions.
              </Text>
              <Pressable
                accessibilityRole="button"
                onPress={() => router.push("/auth")}
                style={[styles.primaryBtn, { backgroundColor: theme.buttonFill }]}
              >
                <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>
                  Sign In / Register
                </Text>
              </Pressable>
            </View>
          ) : (
            <>
              <View style={styles.searchRow}>
                <TextInput
                  testID="social-user-search"
                  value={searchQuery}
                  onChangeText={(t) => {
                    void handleSearch(t);
                  }}
                  placeholder="Search by unique username or user ID..."
                  placeholderTextColor={theme.textMuted}
                  autoCapitalize="none"
                  style={[
                    styles.searchInput,
                    { color: theme.textPrimary, backgroundColor: theme.surface, borderColor: theme.border },
                  ]}
                />
                <Pressable
                  accessibilityRole="button"
                  onPress={() => setGroupModalOpen(true)}
                  style={[styles.newGrpBtn, { backgroundColor: theme.buttonFill }]}
                >
                  <Text style={[styles.newGrpText, { color: theme.buttonText }]}>+ Group</Text>
                </Pressable>
              </View>

              {errorMsg ? <Text style={[styles.err, { color: theme.statusError }]}>{errorMsg}</Text> : null}

              {searchResults.length > 0 ? (
                <View style={[styles.section, { borderColor: theme.border, backgroundColor: theme.surface }]}>
                  <Text style={[styles.sectionTitle, { color: theme.textMuted }]}>MATCHING PROFILES</Text>
                  {searchResults.map((p) => (
                    <Pressable
                      key={p.user_id}
                      accessibilityRole="button"
                      onPress={() =>
                        router.push({ pathname: "/user_profile", params: { id: p.username } })
                      }
                      style={[styles.rowCard, { borderColor: theme.border, backgroundColor: theme.background }]}
                    >
                      <Text style={[styles.rowTitle, { color: theme.textPrimary }]}>
                        {p.display_name} (@{p.username})
                      </Text>
                      <Text style={[styles.rowSub, { color: theme.textSecondary }]}>
                        {p.academic_status} · {p.followers_count} followers
                      </Text>
                    </Pressable>
                  ))}
                </View>
              ) : null}

              {notifications.length > 0 ? (
                <View style={[styles.section, { borderColor: theme.statusSuccess, backgroundColor: theme.surface }]}>
                  <Text style={[styles.sectionTitle, { color: theme.statusSuccess }]}>
                    SHARED LEARNING SESSIONS
                  </Text>
                  {notifications.map((n) => (
                    <Pressable
                      key={n.shared_session_id}
                      accessibilityRole="button"
                      onPress={() =>
                        router.push({
                          pathname: "/shared_session",
                          params: { id: n.shared_session_id },
                        })
                      }
                      style={[styles.rowCard, { borderColor: theme.border, backgroundColor: theme.background }]}
                    >
                      <Text style={[styles.rowTitle, { color: theme.textPrimary }]}>{n.title}</Text>
                      <Text style={[styles.rowSub, { color: theme.textSecondary }]}>
                        From @{n.owner_username} · {n.opened_at ? "Opened" : "New — Tap to Explore"}
                      </Text>
                    </Pressable>
                  ))}
                </View>
              ) : null}

              {loading ? <ActivityIndicator color={theme.textPrimary} /> : null}

              {!loading && chats.length === 0 ? (
                <View style={[styles.emptyBox, { backgroundColor: theme.surface, borderColor: theme.border }]}>
                  <Text style={[styles.emptyTitle, { color: theme.textPrimary }]}>
                    No Conversations Yet
                  </Text>
                  <Text style={[styles.emptyDesc, { color: theme.textSecondary }]}>
                    APOLLON never populates your inbox with fake accounts. Search for a peer by
                    username or ID above, or create a study group (max 200 members).
                  </Text>
                </View>
              ) : (
                <View style={styles.chatList}>
                  {chats.map((c) => (
                    <Pressable
                      key={c.id}
                      accessibilityRole="button"
                      onPress={() =>
                        router.push({
                          pathname: "/chat_room",
                          params: {
                            id: c.id,
                            title: c.title,
                            groupId: c.group_id ?? "",
                          },
                        })
                      }
                      style={[styles.rowCard, { borderColor: theme.border, backgroundColor: theme.surface }]}
                    >
                      <Text style={[styles.rowTitle, { color: theme.textPrimary }]}>
                        {c.title} {c.type === "group" ? `(${c.member_count}/${c.max_members ?? 200})` : ""}
                      </Text>
                      <Text style={[styles.rowSub, { color: theme.textSecondary }]}>
                        {c.last_message_preview || "No messages yet"}
                      </Text>
                    </Pressable>
                  ))}
                </View>
              )}
            </>
          )}
        </View>
      </ScrollView>

      <Modal visible={groupModalOpen} transparent animationType="fade" onRequestClose={() => setGroupModalOpen(false)}>
        <View style={styles.modalBackdrop}>
          <View style={[styles.modalCard, { backgroundColor: theme.background, borderColor: theme.border }]}>
            <Text style={[styles.emptyTitle, { color: theme.textPrimary }]}>
              Create Academic Group (Max 200)
            </Text>
            <TextInput
              value={groupName}
              onChangeText={setGroupName}
              placeholder="Group name (e.g. Orbital Mechanics Study)"
              placeholderTextColor={theme.textMuted}
              style={[styles.searchInput, { color: theme.textPrimary, backgroundColor: theme.surface, borderColor: theme.border }]}
            />
            <TextInput
              value={groupDesc}
              onChangeText={setGroupDesc}
              placeholder="Academic focus description"
              placeholderTextColor={theme.textMuted}
              style={[styles.searchInput, { color: theme.textPrimary, backgroundColor: theme.surface, borderColor: theme.border }]}
            />
            <View style={styles.searchRow}>
              <Pressable
                accessibilityRole="button"
                onPress={() => setGroupModalOpen(false)}
                style={[styles.backBtn, { flex: 1, alignItems: "center", borderColor: theme.border }]}
              >
                <Text style={[styles.backText, { color: theme.textPrimary }]}>Cancel</Text>
              </Pressable>
              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  void handleCreateGroup();
                }}
                style={[styles.primaryBtn, { flex: 1, backgroundColor: theme.buttonFill }]}
              >
                <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>Create</Text>
              </Pressable>
            </View>
          </View>
        </View>
      </Modal>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1 },
  scroll: { padding: 16, alignItems: "center" },
  container: { width: "100%", maxWidth: 740, gap: 14 },
  header: { flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 8 },
  backBtn: { minHeight: 44, paddingHorizontal: 12, borderWidth: 1, borderRadius: 10, justifyContent: "center" },
  backText: { fontSize: 13, fontWeight: "700" },
  title: { fontSize: 18, fontWeight: "800" },
  searchRow: { flexDirection: "row", gap: 8, alignItems: "center" },
  searchInput: { flex: 1, minHeight: 46, borderWidth: 1, borderRadius: 10, paddingHorizontal: 12, fontSize: 14 },
  newGrpBtn: { minHeight: 46, borderRadius: 10, paddingHorizontal: 14, justifyContent: "center" },
  newGrpText: { fontSize: 13, fontWeight: "700" },
  err: { fontSize: 12, fontWeight: "600" },
  section: { borderWidth: 1, borderRadius: 12, padding: 12, gap: 8 },
  sectionTitle: { fontSize: 11, fontWeight: "700", letterSpacing: 0.7 },
  chatList: { gap: 10 },
  rowCard: { borderWidth: 1, borderRadius: 10, padding: 12, minHeight: 54, gap: 4 },
  rowTitle: { fontSize: 14, fontWeight: "700" },
  rowSub: { fontSize: 12 },
  emptyBox: { borderWidth: 1, borderRadius: 12, padding: 18, gap: 10 },
  emptyTitle: { fontSize: 16, fontWeight: "700" },
  emptyDesc: { fontSize: 13, lineHeight: 19 },
  primaryBtn: { minHeight: 46, borderRadius: 8, alignItems: "center", justifyContent: "center", paddingHorizontal: 16 },
  primaryBtnText: { fontSize: 14, fontWeight: "700" },
  modalBackdrop: { flex: 1, backgroundColor: "rgba(0,0,0,0.45)", justifyContent: "center", padding: 20 },
  modalCard: { borderWidth: 1, borderRadius: 14, padding: 16, gap: 12 },
});
