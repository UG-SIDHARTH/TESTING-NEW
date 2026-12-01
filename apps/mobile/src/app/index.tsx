import {
  AttachmentMetadata,
  ConversationSummary,
  InterruptContext,
  InterruptionAction,
  LearningMode,
  MessageRecord,
} from "@apollon/schemas";
import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioRecorder,
} from "expo-audio";
import * as Clipboard from "expo-clipboard";
import { router } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { AttachmentSheetModal } from "../features/learning/AttachmentSheetModal";
import { HistoryDrawer } from "../features/learning/HistoryDrawer";
import { MessageList } from "../features/learning/MessageList";
import { ModeSelectorModal } from "../features/learning/ModeSelectorModal";
import { OptionsMenuModal } from "../features/learning/OptionsMenuModal";
import { ShareSessionModal } from "../features/learning/ShareSessionModal";
import { getModeDefinition } from "../features/learning/modes";
import {
  UploadableAsset,
  deleteConversation,
  getConversation,
  listConversations,
  streamChatTurn,
  transcribeVoiceAudio,
  updateConversation,
  uploadAttachment,
} from "../services/brainClient";
import {
  clearCachedSessionSnapshot,
  isNetworkOrOutageError,
  readCachedSessionSnapshot,
  setNetworkOffline,
  useNetworkStatus,
  writeCachedSessionSnapshot,
} from "../store/sessionCache";
import { simulationStore, useSimulationStore } from "../store/simulationStore";
import { getMonochromeTheme } from "../theme/tokens";

export default function MainLearningScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const { isOffline } = useNetworkStatus();
  const [initialSnapshot] = useState(() => readCachedSessionSnapshot());

  const [mode, setMode] = useState<LearningMode>(initialSnapshot.mode);
  const [visualsEnabled, setVisualsEnabled] = useState(initialSnapshot.visualsEnabled);
  const [declaredLevel, setDeclaredLevel] = useState(initialSnapshot.declaredLevel);

  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [historyQuery, setHistoryQuery] = useState("");

  const [activeConvId, setActiveConvId] = useState<string | null>(initialSnapshot.activeConvId);
  const [messages, setMessages] = useState<MessageRecord[]>(initialSnapshot.messages);

  const [inputText, setInputText] = useState(initialSnapshot.draftText);
  const [pendingAttachments, setPendingAttachments] = useState<AttachmentMetadata[]>([]);
  const [uploadingAsset, setUploadingAsset] = useState(false);
  const [activeInterrupt, setActiveInterrupt] = useState<InterruptContext | null>(null);
  const { pendingDiagramInterrupt } = useSimulationStore();

  const effectiveInterrupt = activeInterrupt ?? pendingDiagramInterrupt;

  const [streaming, setStreaming] = useState(false);
  const [streamStatus, setStreamStatus] = useState<string | null>(null);
  const [streamDelta, setStreamDelta] = useState("");
  const abortRef = useRef<AbortController | null>(null);

  const [bannerMsg, setBannerMsg] = useState<string | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [modeModalOpen, setModeModalOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [attachOpen, setAttachOpen] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);

  const [isRecording, setIsRecording] = useState(false);
  const audioRecorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);

  const refreshHistory = useCallback(async (query = "") => {
    setHistoryLoading(true);
    setHistoryError(null);
    try {
      const items = await listConversations(query);
      setConversations(items);
    } catch (err) {
      setHistoryError(err instanceof Error ? err.message : "Failed to load history");
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    writeCachedSessionSnapshot({
      activeConvId,
      mode,
      visualsEnabled,
      declaredLevel,
      messages,
      draftText: inputText,
    });
  }, [activeConvId, mode, visualsEnabled, declaredLevel, messages, inputText]);

  useEffect(() => {
    let cancelled = false;
    listConversations("")
      .then((items) => {
        if (!cancelled) {
          setConversations(items);
          setNetworkOffline(false);
        }
      })
      .catch((err) => {
        if (!cancelled && isNetworkOrOutageError(err)) {
          setNetworkOffline(true);
        }
      });

    if (initialSnapshot.activeConvId) {
      getConversation(initialSnapshot.activeConvId)
        .then((detail) => {
          if (!cancelled) {
            setMessages(detail.messages);
            setMode(detail.mode);
            setVisualsEnabled(detail.visuals_enabled);
            setDeclaredLevel(detail.declared_level ?? "");
          }
        })
        .catch(() => {
          // Retain cached local snapshot when offline or interrupted.
        });
    }
    return () => {
      cancelled = true;
    };
  }, [initialSnapshot.activeConvId]);

  const handleSelectConversation = useCallback(async (id: string) => {
    setBannerMsg(null);
    try {
      const detail = await getConversation(id);
      setActiveConvId(detail.id);
      setMode(detail.mode);
      setVisualsEnabled(detail.visuals_enabled);
      setDeclaredLevel(detail.declared_level ?? "");
      setMessages(detail.messages);
    } catch (err) {
      setBannerMsg(err instanceof Error ? err.message : "Failed to open conversation");
    }
  }, []);

  const handleNewConversation = useCallback(() => {
    if (abortRef.current) {
      abortRef.current.abort();
    }
    setActiveConvId(null);
    setMessages([]);
    setPendingAttachments([]);
    setStreamDelta("");
    setStreamStatus(null);
    setBannerMsg(null);
    clearCachedSessionSnapshot();
  }, []);

  const handleRenameConversation = useCallback(
    async (id: string, newTitle: string) => {
      await updateConversation(id, { title: newTitle });
      await refreshHistory(historyQuery);
    },
    [historyQuery, refreshHistory]
  );

  const handleDeleteConversation = useCallback(
    async (id: string) => {
      await deleteConversation(id);
      if (id === activeConvId) {
        handleNewConversation();
      }
      await refreshHistory(historyQuery);
    },
    [activeConvId, handleNewConversation, historyQuery, refreshHistory]
  );

  const handleAssetPicked = useCallback(async (asset: UploadableAsset) => {
    setUploadingAsset(true);
    setBannerMsg(null);
    try {
      const uploaded = await uploadAttachment(asset);
      setPendingAttachments((prev) => [...prev, uploaded]);
    } catch (err) {
      setBannerMsg(err instanceof Error ? err.message : "Attachment upload failed");
    } finally {
      setUploadingAsset(false);
    }
  }, []);

  const handleSend = useCallback(
    async (overrideText?: string) => {
      const textToSend = (overrideText ?? inputText).trim();
      if (!textToSend && pendingAttachments.length === 0) {
        return;
      }
      if (streaming) {
        return;
      }

      setBannerMsg(null);
      if (!overrideText) {
        setInputText("");
      }
      const attachmentsToSend = [...pendingAttachments];
      const interruptToSend = effectiveInterrupt;
      setPendingAttachments([]);
      setActiveInterrupt(null);
      simulationStore.setPendingInterrupt(null);

      const optimisticUserMsg: MessageRecord = {
        id: `temp-${Date.now()}`,
        conversation_id: activeConvId ?? "pending",
        role: "user",
        raw_text: textToSend || "Uploaded academic material",
        input_type: attachmentsToSend.some((a) => a.kind === "audio")
          ? "voice"
          : attachmentsToSend.length > 0
            ? "document"
            : "text",
        dual_channel: null,
        attachments: attachmentsToSend,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, optimisticUserMsg]);
      setStreaming(true);
      setStreamStatus("Connecting to APOLLON Brain...");
      setStreamDelta("");

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        await streamChatTurn(
          {
            conversation_id: activeConvId,
            mode,
            message_text: textToSend,
            input_type: optimisticUserMsg.input_type,
            visuals_enabled: visualsEnabled,
            declared_level: mode === "direct" && declaredLevel.trim() ? declaredLevel.trim() : null,
            attachment_ids: attachmentsToSend.map((a) => a.asset_id),
            interrupt_context: interruptToSend,
          },
          {
            onMeta: (meta) => {
              setActiveConvId(meta.conversation_id);
            },
            onStatus: (st) => {
              setStreamStatus(st.detail);
            },
            onDelta: (delta) => {
              setStreamDelta((prev) => prev + delta.text_chunk);
            },
            onFinal: (finalPayload) => {
              setActiveConvId(finalPayload.conversation.id);
              setMessages((prev) => {
                const withoutOptimistic = prev.filter((m) => m.id !== optimisticUserMsg.id);
                return [
                  ...withoutOptimistic,
                  finalPayload.user_message,
                  finalPayload.assistant_message,
                ];
              });
              void refreshHistory(historyQuery);
            },
          },
          controller.signal
        );
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          const msg = err instanceof Error ? err.message : "Failed to stream response";
          if (isNetworkOrOutageError(err)) {
            setNetworkOffline(true);
            setMessages((prev) => prev.filter((m) => m.id !== optimisticUserMsg.id));
            if (!overrideText && textToSend) {
              setInputText(textToSend);
              setPendingAttachments(attachmentsToSend);
            }
            setBannerMsg(
              "Connection lost — your draft has been preserved locally. Reconnect and tap Retry."
            );
          } else {
            setBannerMsg(msg);
          }
        }
      } finally {
        setStreaming(false);
        setStreamStatus(null);
        setStreamDelta("");
        abortRef.current = null;
      }
    },
    [
      activeConvId,
      declaredLevel,
      effectiveInterrupt,
      historyQuery,
      inputText,
      mode,
      pendingAttachments,
      refreshHistory,
      streaming,
      visualsEnabled,
    ]
  );

  const handleMicPress = useCallback(async () => {
    setBannerMsg(null);
    if (isRecording) {
      try {
        await audioRecorder.stop();
        setIsRecording(false);
        const uri = audioRecorder.uri;
        if (uri) {
          let webFile: File | undefined;
          if (Platform.OS === "web") {
            const resp = await fetch(uri);
            const blob = await resp.blob();
            webFile = new File([blob], `voice_${Date.now()}.webm`, {
              type: blob.type || "audio/webm",
            });
          }
          const uploadObj: UploadableAsset = {
            uri,
            name: `voice_${Date.now()}.m4a`,
            mimeType: Platform.OS === "web" ? "audio/webm" : "audio/m4a",
            webFile,
          };
          await handleAssetPicked(uploadObj);
          try {
            const stt = await transcribeVoiceAudio(uploadObj);
            if (stt.transcript) {
              setInputText((prev) => (prev ? `${prev} ${stt.transcript}` : stt.transcript));
              setBannerMsg(`Transcribed via ${stt.provider_label}.`);
            } else if (stt.note) {
              setBannerMsg(stt.note);
            }
          } catch {
            setBannerMsg("Audio attached. Type any question or press Send.");
          }
        }
      } catch (err) {
        setIsRecording(false);
        setBannerMsg(err instanceof Error ? err.message : "Could not finish recording");
      }
      return;
    }

    const perm = await requestRecordingPermissionsAsync();
    if (!perm.granted) {
      setBannerMsg(
        "Microphone permission denied. Text input and attachments remain fully available."
      );
      return;
    }
    try {
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      await audioRecorder.prepareToRecordAsync();
      audioRecorder.record();
      setIsRecording(true);
    } catch (err) {
      setIsRecording(false);
      setBannerMsg(
        err instanceof Error
          ? `Audio capture unavailable here (${err.message}). Type your question instead.`
          : "Audio capture unavailable; use text input."
      );
    }
  }, [audioRecorder, handleAssetPicked, isRecording]);

  const handleCancelRecording = useCallback(async () => {
    try {
      await audioRecorder.stop();
    } catch {
      // Ignore stop errors on cancel.
    } finally {
      setIsRecording(false);
      setBannerMsg("Voice recording cancelled.");
    }
  }, [audioRecorder]);

  const handleCopyConversation = useCallback(async () => {
    if (messages.length === 0) {
      setBannerMsg("Nothing to copy in an empty conversation.");
      return;
    }
    const transcript = messages
      .map((m) => `${m.role === "user" ? "Student" : "APOLLON"}: ${m.raw_text}`)
      .join("\n\n");
    await Clipboard.setStringAsync(transcript);
    setBannerMsg("Conversation copied to clipboard.");
  }, [messages]);

  const activeModeDef = getModeDefinition(mode);

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      {/* Top Bar: History Drawer (left) · Mode Selector (center) · Three-dot Menu (right) */}
      <View style={[styles.topBar, { borderBottomColor: theme.border }]}>
        <Pressable
          testID="history-drawer-button"
          accessibilityRole="button"
          accessibilityLabel="Open Conversation History"
          onPress={() => {
            setDrawerOpen(true);
            void refreshHistory(historyQuery);
          }}
          style={[styles.iconBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
        >
          <Text style={[styles.iconText, { color: theme.textPrimary }]}>☰</Text>
        </Pressable>

        <Pressable
          testID="mode-selector-button"
          accessibilityRole="button"
          accessibilityLabel={`Learning mode: ${activeModeDef.label}`}
          onPress={() => setModeModalOpen(true)}
          style={[styles.modePill, { borderColor: theme.border, backgroundColor: theme.surface }]}
        >
          <Text style={[styles.modePillLabel, { color: theme.textPrimary }]}>
            {activeModeDef.label} ▾
          </Text>
          <Text style={[styles.modePillSub, { color: theme.textMuted }]}>
            {activeModeDef.strategyLabel}
          </Text>
        </Pressable>

        <Pressable
          testID="options-menu-button"
          accessibilityRole="button"
          accessibilityLabel="Conversation Options Menu"
          onPress={() => setMenuOpen(true)}
          style={[styles.iconBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
        >
          <Text style={[styles.iconText, { color: theme.textPrimary }]}>⋮</Text>
        </Pressable>
      </View>

      {/* Main Chat / Lecture Stream */}
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === "ios" ? "padding" : undefined}
      >
        <MessageList
          theme={theme}
          activeMode={mode}
          conversationId={activeConvId}
          messages={messages}
          streaming={streaming}
          streamStatus={streamStatus}
          streamDelta={streamDelta}
          onUseStarterPrompt={(starter) => {
            setInputText(starter);
          }}
          onInterruptBlock={(ctx) => {
            setActiveInterrupt(ctx);
          }}
        />

        {/* Status / Permission / Error Banner */}
        {isOffline ? (
          <View
            testID="offline-banner"
            style={[
              styles.banner,
              { backgroundColor: theme.surfaceElevated, borderTopColor: theme.statusError },
            ]}
          >
            <Text style={[styles.bannerText, { color: theme.textPrimary }]}>
              Offline — cached session visible. AI inference and uploads require connection.
            </Text>
            <Pressable
              accessibilityRole="button"
              onPress={() => {
                void refreshHistory(historyQuery);
                if (activeConvId) {
                  void handleSelectConversation(activeConvId);
                }
              }}
              style={styles.bannerClose}
            >
              <Text style={[styles.bannerCloseText, { color: theme.textPrimary }]}>Retry</Text>
            </Pressable>
          </View>
        ) : bannerMsg ? (
          <View
            style={[
              styles.banner,
              { backgroundColor: theme.surfaceElevated, borderTopColor: theme.border },
            ]}
          >
            <Text style={[styles.bannerText, { color: theme.textPrimary }]}>{bannerMsg}</Text>
            <Pressable
              accessibilityRole="button"
              onPress={() => setBannerMsg(null)}
              style={styles.bannerClose}
            >
              <Text style={[styles.bannerCloseText, { color: theme.textMuted }]}>Dismiss</Text>
            </Pressable>
          </View>
        ) : null}

        {/* Bottom Input Dock */}
        <View style={[styles.dock, { borderTopColor: theme.border, backgroundColor: theme.background }]}>
          {effectiveInterrupt ? (
            <View
              style={[
                styles.interruptBox,
                { backgroundColor: theme.surface, borderColor: theme.textPrimary },
              ]}
            >
              <View style={styles.interruptTop}>
                <Text style={[styles.interruptTitle, { color: theme.textPrimary }]}>
                  Asking about: {effectiveInterrupt.target_label}
                </Text>
                <Pressable
                  accessibilityRole="button"
                  onPress={() => {
                    setActiveInterrupt(null);
                    simulationStore.setPendingInterrupt(null);
                  }}
                >
                  <Text style={[styles.bannerCloseText, { color: theme.textMuted }]}>Cancel</Text>
                </Pressable>
              </View>
              <View style={styles.interruptChips}>
                {(["simpler", "deeper", "variable", "derivation"] as InterruptionAction[]).map(
                  (act) => (
                    <Pressable
                      key={act}
                      accessibilityRole="button"
                      onPress={() => {
                        const base = effectiveInterrupt;
                        setActiveInterrupt({ ...base, action: act });
                        simulationStore.setPendingInterrupt(null);
                      }}
                      style={[
                        styles.interruptChip,
                        {
                          borderColor:
                            effectiveInterrupt.action === act ? theme.textPrimary : theme.border,
                          backgroundColor:
                            effectiveInterrupt.action === act ? theme.surfaceElevated : theme.background,
                        },
                      ]}
                    >
                      <Text style={[styles.interruptChipText, { color: theme.textPrimary }]}>
                        {act}
                      </Text>
                    </Pressable>
                  )
                )}
              </View>
            </View>
          ) : null}
          {pendingAttachments.length > 0 || uploadingAsset ? (
            <View style={styles.pendingRow}>
              {uploadingAsset ? (
                <Text style={[styles.uploadingText, { color: theme.textSecondary }]}>
                  Uploading attachment...
                </Text>
              ) : null}
              {pendingAttachments.map((att) => (
                <View
                  key={att.asset_id}
                  style={[
                    styles.pendingChip,
                    { backgroundColor: theme.surface, borderColor: theme.border },
                  ]}
                >
                  <Text numberOfLines={1} style={[styles.pendingName, { color: theme.textPrimary }]}>
                    {att.filename}
                  </Text>
                  <Pressable
                    accessibilityRole="button"
                    accessibilityLabel={`Remove ${att.filename}`}
                    onPress={() =>
                      setPendingAttachments((prev) =>
                        prev.filter((item) => item.asset_id !== att.asset_id)
                      )
                    }
                    style={styles.removeChipBtn}
                  >
                    <Text style={[styles.removeChipText, { color: theme.textMuted }]}>✕</Text>
                  </Pressable>
                </View>
              ))}
            </View>
          ) : null}

          {isRecording ? (
            <View
              style={[
                styles.recordingBar,
                { backgroundColor: theme.surface, borderColor: theme.statusError },
              ]}
            >
              <Text style={[styles.recordingText, { color: theme.statusError }]}>
                ● Recording voice question...
              </Text>
              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  void handleCancelRecording();
                }}
                style={[styles.recBtn, { borderColor: theme.border }]}
              >
                <Text style={[styles.recBtnText, { color: theme.textPrimary }]}>Cancel</Text>
              </Pressable>
              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  void handleMicPress();
                }}
                style={[styles.recBtn, { backgroundColor: theme.buttonFill }]}
              >
                <Text style={[styles.recBtnText, { color: theme.buttonText }]}>Attach</Text>
              </Pressable>
            </View>
          ) : null}

          <View style={styles.inputRow}>
            <Pressable
              testID="plus-attachment-button"
              accessibilityRole="button"
              accessibilityLabel="Add camera, gallery, or document attachment"
              onPress={() => setAttachOpen(true)}
              style={[styles.iconBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.plusText, { color: theme.textPrimary }]}>+</Text>
            </Pressable>

            <TextInput
              testID="chat-text-input"
              accessibilityLabel="Ask APOLLON a question"
              value={inputText}
              onChangeText={setInputText}
              placeholder={`Ask in ${activeModeDef.label} mode...`}
              placeholderTextColor={theme.textMuted}
              multiline
              style={[
                styles.textInput,
                {
                  color: theme.textPrimary,
                  backgroundColor: theme.surface,
                  borderColor: theme.border,
                },
              ]}
            />

            <Pressable
              testID="mic-button"
              accessibilityRole="button"
              accessibilityLabel="Voice input"
              onPress={() => {
                void handleMicPress();
              }}
              style={[
                styles.iconBtn,
                {
                  borderColor: isRecording ? theme.statusError : theme.border,
                  backgroundColor: theme.surface,
                },
              ]}
            >
              <Text style={[styles.micText, { color: isRecording ? theme.statusError : theme.textPrimary }]}>
                Mic
              </Text>
            </Pressable>

            {streaming ? (
              <Pressable
                testID="stop-stream-button"
                accessibilityRole="button"
                accessibilityLabel="Stop generating"
                onPress={() => abortRef.current?.abort()}
                style={[styles.sendBtn, { backgroundColor: theme.statusError }]}
              >
                <Text style={[styles.sendText, { color: "#FFFFFF" }]}>Stop</Text>
              </Pressable>
            ) : (
              <Pressable
                testID="send-button"
                accessibilityRole="button"
                accessibilityLabel="Send message"
                onPress={() => {
                  void handleSend();
                }}
                style={[
                  styles.sendBtn,
                  {
                    backgroundColor: theme.buttonFill,
                    opacity: inputText.trim() || pendingAttachments.length > 0 ? 1 : 0.45,
                  },
                ]}
              >
                <Text style={[styles.sendText, { color: theme.buttonText }]}>Send</Text>
              </Pressable>
            )}
          </View>
        </View>
      </KeyboardAvoidingView>

      {/* Modals & Drawers */}
      <HistoryDrawer
        visible={drawerOpen}
        theme={theme}
        conversations={conversations}
        activeConversationId={activeConvId}
        searchQuery={historyQuery}
        loading={historyLoading}
        error={historyError}
        onSearchChange={(q) => {
          setHistoryQuery(q);
          void refreshHistory(q);
        }}
        onClose={() => setDrawerOpen(false)}
        onSelectConversation={(id) => {
          void handleSelectConversation(id);
        }}
        onNewConversation={handleNewConversation}
        onRenameConversation={handleRenameConversation}
        onDeleteConversation={handleDeleteConversation}
      />

      <ModeSelectorModal
        visible={modeModalOpen}
        theme={theme}
        selectedMode={mode}
        declaredLevel={declaredLevel}
        onChangeDeclaredLevel={setDeclaredLevel}
        onSelectMode={(nextMode) => setMode(nextMode)}
        onClose={() => setModeModalOpen(false)}
      />

      <OptionsMenuModal
        visible={menuOpen}
        theme={theme}
        visualsEnabled={visualsEnabled}
        onClose={() => setMenuOpen(false)}
        onNewConversation={handleNewConversation}
        onCopyConversation={() => {
          void handleCopyConversation();
        }}
        onShareConversation={() => setShareOpen(true)}
        onOpenSocialChat={() => router.push("/social")}
        onOpenProfile={() => router.push("/profile")}
        onOpenAuth={() => router.push("/auth")}
        onOpenSimLab={() => router.push("/sim3d")}
        onToggleVisuals={() => setVisualsEnabled((prev) => !prev)}
        onOpenHealth={() => router.push("/health")}
      />

      <AttachmentSheetModal
        visible={attachOpen}
        theme={theme}
        onClose={() => setAttachOpen(false)}
        onAssetPicked={handleAssetPicked}
      />

      <ShareSessionModal
        visible={shareOpen}
        theme={theme}
        conversationId={activeConvId}
        onClose={() => setShareOpen(false)}
        onShared={(msg) => setBannerMsg(msg)}
        onOpenAuth={() => router.push("/auth")}
      />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  safeArea: { flex: 1 },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderBottomWidth: 1,
    gap: 8,
  },
  iconBtn: {
    minWidth: 44,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 8,
  },
  iconText: {
    fontSize: 18,
    fontWeight: "700",
  },
  plusText: {
    fontSize: 22,
    fontWeight: "600",
  },
  micText: {
    fontSize: 12,
    fontWeight: "700",
  },
  modePill: {
    flex: 1,
    maxWidth: 320,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 4,
    alignItems: "center",
    justifyContent: "center",
  },
  modePillLabel: {
    fontSize: 14,
    fontWeight: "700",
  },
  modePillSub: {
    fontSize: 10,
    fontWeight: "600",
  },
  banner: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderTopWidth: 1,
    gap: 10,
  },
  bannerText: {
    flex: 1,
    fontSize: 12,
    lineHeight: 16,
  },
  bannerClose: {
    minHeight: 36,
    justifyContent: "center",
    paddingHorizontal: 6,
  },
  bannerCloseText: {
    fontSize: 12,
    fontWeight: "700",
  },
  dock: {
    borderTopWidth: 1,
    paddingHorizontal: 12,
    paddingVertical: 10,
    gap: 8,
    width: "100%",
    maxWidth: 800,
    alignSelf: "center",
  },
  interruptBox: {
    borderWidth: 1,
    borderRadius: 10,
    padding: 10,
    gap: 8,
  },
  interruptTop: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  interruptTitle: {
    fontSize: 12,
    fontWeight: "700",
  },
  interruptChips: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
  },
  interruptChip: {
    minHeight: 32,
    borderWidth: 1,
    borderRadius: 6,
    paddingHorizontal: 10,
    justifyContent: "center",
  },
  interruptChipText: {
    fontSize: 12,
    fontWeight: "600",
  },
  pendingRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
    alignItems: "center",
  },
  uploadingText: {
    fontSize: 12,
    fontWeight: "600",
  },
  pendingChip: {
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 1,
    borderRadius: 8,
    paddingLeft: 10,
    gap: 4,
    maxWidth: 200,
  },
  pendingName: {
    fontSize: 12,
    fontWeight: "600",
    flexShrink: 1,
  },
  removeChipBtn: {
    minWidth: 32,
    minHeight: 32,
    alignItems: "center",
    justifyContent: "center",
  },
  removeChipText: {
    fontSize: 12,
    fontWeight: "700",
  },
  recordingBar: {
    flexDirection: "row",
    alignItems: "center",
    borderWidth: 1,
    borderRadius: 10,
    padding: 8,
    gap: 8,
  },
  recordingText: {
    flex: 1,
    fontSize: 12,
    fontWeight: "700",
  },
  recBtn: {
    minHeight: 38,
    paddingHorizontal: 12,
    borderWidth: 1,
    borderRadius: 8,
    justifyContent: "center",
  },
  recBtnText: {
    fontSize: 12,
    fontWeight: "700",
  },
  inputRow: {
    flexDirection: "row",
    alignItems: "flex-end",
    gap: 8,
  },
  textInput: {
    flex: 1,
    minHeight: 44,
    maxHeight: 130,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: 12,
    paddingVertical: 10,
    fontSize: 15,
  },
  sendBtn: {
    minHeight: 44,
    minWidth: 62,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 14,
  },
  sendText: {
    fontSize: 14,
    fontWeight: "700",
  },
});
