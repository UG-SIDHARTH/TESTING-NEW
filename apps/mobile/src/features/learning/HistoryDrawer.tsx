import { ConversationSummary } from "@apollon/schemas";
import { useState } from "react";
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

import { MonochromeTheme } from "../../theme/tokens";

interface HistoryDrawerProps {
  visible: boolean;
  theme: MonochromeTheme;
  conversations: ConversationSummary[];
  activeConversationId: string | null;
  searchQuery: string;
  loading: boolean;
  error: string | null;
  onSearchChange: (q: string) => void;
  onClose: () => void;
  onSelectConversation: (id: string) => void;
  onNewConversation: () => void;
  onRenameConversation: (id: string, newTitle: string) => Promise<void>;
  onDeleteConversation: (id: string) => Promise<void>;
}

export function HistoryDrawer({
  visible,
  theme,
  conversations,
  activeConversationId,
  searchQuery,
  loading,
  error,
  onSearchChange,
  onClose,
  onSelectConversation,
  onNewConversation,
  onRenameConversation,
  onDeleteConversation,
}: HistoryDrawerProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftTitle, setDraftTitle] = useState("");
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const commitRename = async (id: string) => {
    const trimmed = draftTitle.trim();
    if (!trimmed) {
      setEditingId(null);
      return;
    }
    await onRenameConversation(id, trimmed);
    setEditingId(null);
  };

  return (
    <Modal
      visible={visible}
      transparent
      animationType="fade"
      onRequestClose={onClose}
    >
      <View style={styles.backdrop}>
        <View
          testID="history-drawer"
          style={[
            styles.drawer,
            { backgroundColor: theme.background, borderRightColor: theme.border },
          ]}
        >
          <View style={[styles.header, { borderBottomColor: theme.border }]}>
            <Text style={[styles.title, { color: theme.textPrimary }]}>
              Learning History
            </Text>
            <Pressable
              testID="close-history-button"
              accessibilityRole="button"
              accessibilityLabel="Close History Drawer"
              onPress={onClose}
              style={[styles.iconButton, { borderColor: theme.border }]}
            >
              <Text style={[styles.iconText, { color: theme.textPrimary }]}>✕</Text>
            </Pressable>
          </View>

          <View style={styles.controls}>
            <Pressable
              testID="new-conversation-button"
              accessibilityRole="button"
              accessibilityLabel="New Learning Session"
              onPress={() => {
                onNewConversation();
                onClose();
              }}
              style={[styles.newButton, { backgroundColor: theme.buttonFill }]}
            >
              <Text style={[styles.newButtonText, { color: theme.buttonText }]}>
                + New Learning Session
              </Text>
            </Pressable>

            <TextInput
              testID="history-search-input"
              accessibilityLabel="Search conversations"
              value={searchQuery}
              onChangeText={onSearchChange}
              placeholder="Search AI conversations..."
              placeholderTextColor={theme.textMuted}
              style={[
                styles.searchInput,
                {
                  color: theme.textPrimary,
                  backgroundColor: theme.surface,
                  borderColor: theme.border,
                },
              ]}
            />
          </View>

          {error ? (
            <Text style={[styles.errorText, { color: theme.statusError }]}>{error}</Text>
          ) : null}

          <ScrollView style={styles.list} contentContainerStyle={styles.listContent}>
            {loading ? (
              <View style={styles.stateBox}>
                <ActivityIndicator color={theme.textPrimary} />
                <Text style={[styles.stateText, { color: theme.textSecondary }]}>
                  Loading conversations...
                </Text>
              </View>
            ) : conversations.length === 0 ? (
              <View style={styles.stateBox}>
                <Text style={[styles.stateText, { color: theme.textMuted }]}>
                  {searchQuery.trim()
                    ? "No matching learning sessions found."
                    : "No saved AI conversations yet. Ask a question to begin."}
                </Text>
              </View>
            ) : (
              conversations.map((conv) => {
                const isActive = conv.id === activeConversationId;
                const isEditing = editingId === conv.id;
                const isConfirmingDelete = confirmDeleteId === conv.id;

                return (
                  <View
                    key={conv.id}
                    style={[
                      styles.itemCard,
                      {
                        backgroundColor: isActive ? theme.surfaceElevated : theme.surface,
                        borderColor: isActive ? theme.textPrimary : theme.border,
                      },
                    ]}
                  >
                    {isEditing ? (
                      <View style={styles.renameRow}>
                        <TextInput
                          testID={`rename-input-${conv.id}`}
                          value={draftTitle}
                          onChangeText={setDraftTitle}
                          style={[
                            styles.renameInput,
                            {
                              color: theme.textPrimary,
                              backgroundColor: theme.background,
                              borderColor: theme.border,
                            },
                          ]}
                          autoFocus
                        />
                        <Pressable
                          accessibilityRole="button"
                          onPress={() => {
                            void commitRename(conv.id);
                          }}
                          style={[styles.smallBtn, { backgroundColor: theme.buttonFill }]}
                        >
                          <Text style={[styles.smallBtnText, { color: theme.buttonText }]}>
                            Save
                          </Text>
                        </Pressable>
                      </View>
                    ) : (
                      <Pressable
                        testID={`history-item-${conv.id}`}
                        accessibilityRole="button"
                        onPress={() => {
                          onSelectConversation(conv.id);
                          onClose();
                        }}
                        style={styles.itemBody}
                      >
                        <Text
                          numberOfLines={2}
                          style={[styles.itemTitle, { color: theme.textPrimary }]}
                        >
                          {conv.title}
                        </Text>
                        <Text style={[styles.itemMeta, { color: theme.textMuted }]}>
                          {conv.mode.toUpperCase()} · {conv.message_count} msgs
                        </Text>
                      </Pressable>
                    )}

                    <View style={styles.itemActions}>
                      <Pressable
                        accessibilityRole="button"
                        accessibilityLabel={`Rename ${conv.title}`}
                        onPress={() => {
                          setConfirmDeleteId(null);
                          setEditingId(conv.id);
                          setDraftTitle(conv.title);
                        }}
                        style={[styles.actionBtn, { borderColor: theme.border }]}
                      >
                        <Text style={[styles.actionText, { color: theme.textSecondary }]}>
                          Rename
                        </Text>
                      </Pressable>

                      {isConfirmingDelete ? (
                        <Pressable
                          accessibilityRole="button"
                          accessibilityLabel={`Confirm delete ${conv.title}`}
                          onPress={() => {
                            void onDeleteConversation(conv.id).then(() => {
                              setConfirmDeleteId(null);
                            });
                          }}
                          style={[styles.actionBtn, { borderColor: theme.statusError }]}
                        >
                          <Text style={[styles.actionText, { color: theme.statusError }]}>
                            Confirm
                          </Text>
                        </Pressable>
                      ) : (
                        <Pressable
                          accessibilityRole="button"
                          accessibilityLabel={`Delete ${conv.title}`}
                          onPress={() => {
                            setEditingId(null);
                            setConfirmDeleteId(conv.id);
                          }}
                          style={[styles.actionBtn, { borderColor: theme.border }]}
                        >
                          <Text style={[styles.actionText, { color: theme.textSecondary }]}>
                            Delete
                          </Text>
                        </Pressable>
                      )}
                    </View>
                  </View>
                );
              })
            )}
          </ScrollView>
        </View>
        <Pressable style={styles.dismissArea} onPress={onClose} />
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    flexDirection: "row",
    backgroundColor: "rgba(0,0,0,0.45)",
  },
  dismissArea: {
    flex: 1,
  },
  drawer: {
    width: "84%",
    maxWidth: 340,
    height: "100%",
    borderRightWidth: 1,
    paddingTop: 16,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingHorizontal: 16,
    paddingBottom: 12,
    borderBottomWidth: 1,
  },
  title: {
    fontSize: 18,
    fontWeight: "700",
  },
  iconButton: {
    minWidth: 44,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  iconText: {
    fontSize: 16,
    fontWeight: "700",
  },
  controls: {
    padding: 16,
    gap: 10,
  },
  newButton: {
    minHeight: 46,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 14,
  },
  newButtonText: {
    fontSize: 14,
    fontWeight: "700",
  },
  searchInput: {
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    fontSize: 14,
  },
  errorText: {
    paddingHorizontal: 16,
    fontSize: 12,
    marginBottom: 8,
  },
  list: {
    flex: 1,
  },
  listContent: {
    paddingHorizontal: 16,
    paddingBottom: 24,
    gap: 10,
  },
  stateBox: {
    paddingVertical: 24,
    alignItems: "center",
    gap: 8,
  },
  stateText: {
    fontSize: 13,
    textAlign: "center",
  },
  itemCard: {
    borderWidth: 1,
    borderRadius: 10,
    padding: 10,
    gap: 8,
  },
  itemBody: {
    minHeight: 44,
    justifyContent: "center",
    gap: 4,
  },
  itemTitle: {
    fontSize: 14,
    fontWeight: "700",
  },
  itemMeta: {
    fontSize: 11,
    fontWeight: "600",
  },
  itemActions: {
    flexDirection: "row",
    gap: 8,
  },
  actionBtn: {
    minHeight: 36,
    minWidth: 68,
    borderWidth: 1,
    borderRadius: 6,
    paddingHorizontal: 10,
    alignItems: "center",
    justifyContent: "center",
  },
  actionText: {
    fontSize: 12,
    fontWeight: "600",
  },
  renameRow: {
    flexDirection: "row",
    gap: 8,
    alignItems: "center",
  },
  renameInput: {
    flex: 1,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 10,
    fontSize: 14,
  },
  smallBtn: {
    minHeight: 44,
    paddingHorizontal: 14,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  smallBtnText: {
    fontSize: 13,
    fontWeight: "700",
  },
});
