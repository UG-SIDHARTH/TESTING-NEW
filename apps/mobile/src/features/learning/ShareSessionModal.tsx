import { ChatRoomSummary, SocialProfileView } from "@apollon/schemas";
import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import {
  listSocialChats,
  openDirectChat,
  searchSocialUsers,
  shareLearningSession,
} from "../../services/brainClient";
import { useAuthStore } from "../../store/authStore";
import { MonochromeTheme } from "../../theme/tokens";

interface ShareSessionModalProps {
  visible: boolean;
  theme: MonochromeTheme;
  conversationId: string | null;
  onClose: () => void;
  onShared: (message: string, sharedSessionId: string) => void;
  onOpenAuth: () => void;
}

export function ShareSessionModal({
  visible,
  theme,
  conversationId,
  onClose,
  onShared,
  onOpenAuth,
}: ShareSessionModalProps) {
  const { token } = useAuthStore();

  const [chats, setChats] = useState<ChatRoomSummary[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<SocialProfileView[]>([]);
  const [searching, setSearching] = useState(false);
  const [loadingChats, setLoadingChats] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [selectedChat, setSelectedChat] = useState<ChatRoomSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!visible || !token) {
      return;
    }
    let cancelled = false;
    listSocialChats()
      .then((items) => {
        if (!cancelled) {
          setChats(items);
          setLoadingChats(false);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load chats");
          setLoadingChats(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [visible, token]);

  const handleClose = () => {
    setSelectedChat(null);
    setError(null);
    setSearchQuery("");
    setSearchResults([]);
    onClose();
  };

  const handleSearch = async () => {
    const trimmed = searchQuery.trim();
    if (!trimmed) {
      setSearchResults([]);
      return;
    }
    setSearching(true);
    setError(null);
    try {
      const results = await searchSocialUsers(trimmed);
      setSearchResults(results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to search users");
    } finally {
      setSearching(false);
    }
  };

  const handleSelectProfile = async (profile: SocialProfileView) => {
    setError(null);
    setLoadingChats(true);
    try {
      const room = await openDirectChat(profile.user_id);
      setSelectedChat(room);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cannot open chat with this user");
    } finally {
      setLoadingChats(false);
    }
  };

  const handleConfirmShare = async () => {
    if (!conversationId || !selectedChat) {
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const shared = await shareLearningSession({
        conversation_id: conversationId,
        target_chat_id: selectedChat.id,
        confirmed: true,
      });
      setSelectedChat(null);
      setSearchQuery("");
      setSearchResults([]);
      onClose();
      onShared(`Shared complete learning session to ${selectedChat.title}.`, shared.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to share session");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={handleClose}>
      <Pressable style={styles.backdrop} onPress={handleClose}>
        <Pressable
          onPress={(e) => e.stopPropagation()}
          testID="share-session-modal"
          style={[
            styles.sheet,
            { backgroundColor: theme.background, borderColor: theme.border },
          ]}
        >
          <View style={styles.headerRow}>
            <Text style={[styles.title, { color: theme.textPrimary }]}>
              Share Complete Learning Session
            </Text>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Close share dialog"
              onPress={handleClose}
              style={[styles.closeBtn, { borderColor: theme.border }]}
            >
              <Text style={[styles.closeText, { color: theme.textPrimary }]}>Close</Text>
            </Pressable>
          </View>

          {!token ? (
            <View style={styles.noticeBox}>
              <Text style={[styles.bodyText, { color: theme.textSecondary }]}>
                Sign in to search classmates, open a 1:1 or group chat, and share a read-only
                learning session snapshot.
              </Text>
              <Pressable
                testID="share-open-auth-btn"
                accessibilityRole="button"
                onPress={() => {
                  handleClose();
                  onOpenAuth();
                }}
                style={[styles.primaryBtn, { backgroundColor: theme.buttonFill }]}
              >
                <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>
                  Account / Sign In
                </Text>
              </Pressable>
            </View>
          ) : !conversationId ? (
            <View style={styles.noticeBox}>
              <Text style={[styles.bodyText, { color: theme.textSecondary }]}>
                Send at least one learning message before sharing this conversation.
              </Text>
            </View>
          ) : selectedChat ? (
            <View testID="share-confirmation-step" style={styles.noticeBox}>
              <Text style={[styles.confirmHeading, { color: theme.textPrimary }]}>
                Confirm Session Share
              </Text>
              <Text style={[styles.bodyText, { color: theme.textSecondary }]}>
                Recipient: {selectedChat.title} ({selectedChat.type === "group" ? "Group" : "1:1"})
              </Text>
              <Text style={[styles.bodyText, { color: theme.textPrimary }]}>
                Share this complete learning session — including prompts, derivations, equations,
                2D diagrams, and interactive 3D simulation configurations — as an explorable
                read-only snapshot?
              </Text>
              {error ? <Text style={[styles.errorText, { color: theme.statusError }]}>{error}</Text> : null}
              <View style={styles.confirmRow}>
                <Pressable
                  testID="share-confirm-cancel-btn"
                  accessibilityRole="button"
                  disabled={submitting}
                  onPress={() => setSelectedChat(null)}
                  style={[styles.secondaryBtn, { borderColor: theme.border }]}
                >
                  <Text style={[styles.secondaryBtnText, { color: theme.textPrimary }]}>Cancel</Text>
                </Pressable>
                <Pressable
                  testID="share-confirm-yes-btn"
                  accessibilityRole="button"
                  disabled={submitting}
                  onPress={() => {
                    void handleConfirmShare();
                  }}
                  style={[styles.primaryBtn, { backgroundColor: theme.buttonFill, flex: 1 }]}
                >
                  <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>
                    {submitting ? "Sharing..." : "Yes, Share"}
                  </Text>
                </Pressable>
              </View>
            </View>
          ) : (
            <ScrollView style={styles.scrollArea} contentContainerStyle={styles.scrollContent}>
              <Text style={[styles.sectionLabel, { color: theme.textMuted }]}>
                Search Recipient by Username or ID
              </Text>
              <View style={styles.searchRow}>
                <TextInput
                  testID="share-user-search-input"
                  value={searchQuery}
                  onChangeText={setSearchQuery}
                  placeholder="Enter username or user ID..."
                  placeholderTextColor={theme.textMuted}
                  autoCapitalize="none"
                  onSubmitEditing={() => {
                    void handleSearch();
                  }}
                  style={[
                    styles.searchInput,
                    {
                      color: theme.textPrimary,
                      borderColor: theme.border,
                      backgroundColor: theme.surface,
                    },
                  ]}
                />
                <Pressable
                  testID="share-user-search-btn"
                  accessibilityRole="button"
                  onPress={() => {
                    void handleSearch();
                  }}
                  style={[styles.searchBtn, { backgroundColor: theme.buttonFill }]}
                >
                  <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>Find</Text>
                </Pressable>
              </View>

              {searching || loadingChats ? (
                <ActivityIndicator color={theme.textPrimary} style={styles.loader} />
              ) : null}

              {error ? <Text style={[styles.errorText, { color: theme.statusError }]}>{error}</Text> : null}

              {searchResults.length > 0 ? (
                <View style={styles.listBlock}>
                  <Text style={[styles.sectionLabel, { color: theme.textMuted }]}>Search Results</Text>
                  {searchResults.map((profile) => (
                    <Pressable
                      key={profile.user_id}
                      testID={`share-user-result-${profile.username}`}
                      accessibilityRole="button"
                      onPress={() => {
                        void handleSelectProfile(profile);
                      }}
                      style={[
                        styles.rowCard,
                        { borderColor: theme.border, backgroundColor: theme.surface },
                      ]}
                    >
                      <View style={styles.rowInfo}>
                        <Text style={[styles.rowTitle, { color: theme.textPrimary }]}>
                          {profile.display_name} (@{profile.username})
                        </Text>
                        <Text style={[styles.rowSub, { color: theme.textMuted }]}>
                          {profile.academic_status || "Student / Researcher"}
                        </Text>
                      </View>
                      <Text style={[styles.selectTag, { color: theme.textPrimary }]}>Select</Text>
                    </Pressable>
                  ))}
                </View>
              ) : null}

              <View style={styles.listBlock}>
                <Text style={[styles.sectionLabel, { color: theme.textMuted }]}>
                  Your 1:1 & Group Chats
                </Text>
                {chats.length === 0 ? (
                  <Text style={[styles.bodyText, { color: theme.textMuted }]}>
                    No active chats yet. Search for a registered user above to open a chat.
                  </Text>
                ) : (
                  chats.map((chat) => (
                    <Pressable
                      key={chat.id}
                      testID={`share-chat-row-${chat.id}`}
                      accessibilityRole="button"
                      onPress={() => setSelectedChat(chat)}
                      style={[
                        styles.rowCard,
                        { borderColor: theme.border, backgroundColor: theme.surface },
                      ]}
                    >
                      <View style={styles.rowInfo}>
                        <Text style={[styles.rowTitle, { color: theme.textPrimary }]}>
                          {chat.title}
                        </Text>
                        <Text style={[styles.rowSub, { color: theme.textMuted }]}>
                          {chat.type === "group" ? `Group · ${chat.member_count}/200` : "1:1 Direct"}
                        </Text>
                      </View>
                      <Text style={[styles.selectTag, { color: theme.textPrimary }]}>Share</Text>
                    </Pressable>
                  ))
                )}
              </View>
            </ScrollView>
          )}
        </Pressable>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.45)",
    justifyContent: "center",
    alignItems: "center",
    padding: 16,
  },
  sheet: {
    width: "100%",
    maxWidth: 460,
    maxHeight: "82%",
    borderWidth: 1,
    borderRadius: 14,
    padding: 16,
    gap: 12,
  },
  headerRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  title: {
    fontSize: 16,
    fontWeight: "700",
    flex: 1,
  },
  closeBtn: {
    minWidth: 44,
    minHeight: 44,
    paddingHorizontal: 12,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  closeText: {
    fontSize: 13,
    fontWeight: "600",
  },
  noticeBox: {
    gap: 12,
    paddingVertical: 4,
  },
  confirmHeading: {
    fontSize: 15,
    fontWeight: "700",
  },
  bodyText: {
    fontSize: 13,
    lineHeight: 19,
  },
  errorText: {
    fontSize: 13,
    fontWeight: "600",
  },
  confirmRow: {
    flexDirection: "row",
    gap: 10,
    marginTop: 4,
  },
  primaryBtn: {
    minHeight: 44,
    borderRadius: 10,
    paddingHorizontal: 16,
    alignItems: "center",
    justifyContent: "center",
  },
  primaryBtnText: {
    fontSize: 14,
    fontWeight: "700",
  },
  secondaryBtn: {
    minHeight: 44,
    minWidth: 96,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: 16,
    alignItems: "center",
    justifyContent: "center",
  },
  secondaryBtnText: {
    fontSize: 14,
    fontWeight: "600",
  },
  scrollArea: {
    flexGrow: 0,
  },
  scrollContent: {
    gap: 12,
    paddingBottom: 8,
  },
  sectionLabel: {
    fontSize: 11,
    fontWeight: "700",
    textTransform: "uppercase",
    letterSpacing: 0.6,
  },
  searchRow: {
    flexDirection: "row",
    gap: 8,
  },
  searchInput: {
    flex: 1,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: 12,
    fontSize: 14,
  },
  searchBtn: {
    minHeight: 44,
    minWidth: 68,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 14,
  },
  loader: {
    marginVertical: 6,
  },
  listBlock: {
    gap: 8,
  },
  rowCard: {
    minHeight: 50,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  rowInfo: {
    flex: 1,
    gap: 2,
  },
  rowTitle: {
    fontSize: 14,
    fontWeight: "600",
  },
  rowSub: {
    fontSize: 12,
  },
  selectTag: {
    fontSize: 13,
    fontWeight: "700",
  },
});
