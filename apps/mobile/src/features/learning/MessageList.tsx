import {
  DualChannelResponse,
  LearningMode,
  MessageRecord,
  WorkspaceBlock,
} from "@apollon/schemas";
import { useState } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { MonochromeTheme } from "../../theme/tokens";
import { getModeDefinition } from "./modes";

interface MessageListProps {
  theme: MonochromeTheme;
  activeMode: LearningMode;
  messages: MessageRecord[];
  streaming: boolean;
  streamStatus: string | null;
  streamDelta: string;
  onUseStarterPrompt: (prompt: string) => void;
}

export function MessageList({
  theme,
  activeMode,
  messages,
  streaming,
  streamStatus,
  streamDelta,
  onUseStarterPrompt,
}: MessageListProps) {
  const modeDef = getModeDefinition(activeMode);

  return (
    <ScrollView
      style={styles.scroll}
      contentContainerStyle={styles.content}
      keyboardShouldPersistTaps="handled"
    >
      <View style={styles.inner}>
        {messages.length === 0 && !streaming ? (
          <View
            testID="empty-chat-state"
            style={[
              styles.emptyCard,
              { backgroundColor: theme.surface, borderColor: theme.border },
            ]}
          >
            <Text style={[styles.emptyEyebrow, { color: theme.textMuted }]}>
              {modeDef.strategyLabel}
            </Text>
            <Text style={[styles.emptyTitle, { color: theme.textPrimary }]}>
              APOLLON · {modeDef.label} Mode
            </Text>
            <Text style={[styles.emptyDesc, { color: theme.textSecondary }]}>
              {modeDef.summary}
            </Text>
            <Pressable
              testID="starter-prompt-button"
              accessibilityRole="button"
              onPress={() => onUseStarterPrompt(modeDef.starterPrompt)}
              style={[
                styles.starterBtn,
                { backgroundColor: theme.background, borderColor: theme.border },
              ]}
            >
              <Text style={[styles.starterLabel, { color: theme.textMuted }]}>
                Try starter prompt:
              </Text>
              <Text style={[styles.starterText, { color: theme.textPrimary }]}>
                {modeDef.starterPrompt}
              </Text>
            </Pressable>
          </View>
        ) : null}

        {messages.map((msg) =>
          msg.role === "user" ? (
            <View key={msg.id} style={styles.userRow}>
              <View
                style={[
                  styles.userBubble,
                  { backgroundColor: theme.buttonFill },
                ]}
              >
                {msg.attachments.length > 0 ? (
                  <View style={styles.attachChips}>
                    {msg.attachments.map((att) => (
                      <View
                        key={att.asset_id}
                        style={[styles.attachChip, { borderColor: theme.border }]}
                      >
                        <Text style={[styles.attachText, { color: theme.buttonText }]}>
                          {att.filename}
                        </Text>
                      </View>
                    ))}
                  </View>
                ) : null}
                <Text style={[styles.userText, { color: theme.buttonText }]}>
                  {msg.raw_text || "Uploaded academic material"}
                </Text>
              </View>
            </View>
          ) : (
            <AssistantMessageCard key={msg.id} msg={msg} theme={theme} />
          )
        )}

        {streaming ? (
          <View
            testID="streaming-card"
            style={[
              styles.assistantCard,
              { backgroundColor: theme.surface, borderColor: theme.border },
            ]}
          >
            <View style={styles.streamHeader}>
              <ActivityIndicator size="small" color={theme.textPrimary} />
              <Text style={[styles.streamStatusText, { color: theme.textSecondary }]}>
                {streamStatus || "Thinking..."}
              </Text>
            </View>
            {streamDelta ? (
              <Text style={[styles.bodyText, { color: theme.textPrimary }]}>
                {streamDelta}
              </Text>
            ) : null}
          </View>
        ) : null}
      </View>
    </ScrollView>
  );
}

function AssistantMessageCard({
  msg,
  theme,
}: {
  msg: MessageRecord;
  theme: MonochromeTheme;
}) {
  const [showVoiceScript, setShowVoiceScript] = useState(false);
  const dc: DualChannelResponse | null = msg.dual_channel;

  if (!dc) {
    return (
      <View
        style={[
          styles.assistantCard,
          { backgroundColor: theme.surface, borderColor: theme.border },
        ]}
      >
        <Text style={[styles.bodyText, { color: theme.textPrimary }]}>{msg.raw_text}</Text>
      </View>
    );
  }

  return (
    <View
      testID={`assistant-card-${dc.mode}`}
      style={[
        styles.assistantCard,
        { backgroundColor: theme.surface, borderColor: theme.border },
      ]}
    >
      <View style={styles.metaTopRow}>
        <Text style={[styles.metaTag, { color: theme.textMuted }]}>
          {dc.mode.toUpperCase()} · {dc.strategy}
        </Text>
        {dc.visual_workspace.diagnostic_state ? (
          <Text style={[styles.metaTag, { color: theme.textSecondary }]}>
            DIAGNOSTIC: {dc.visual_workspace.diagnostic_state.status.toUpperCase()}
          </Text>
        ) : null}
      </View>

      {dc.visual_workspace.blocks.map((block) => (
        <WorkspaceBlockView key={block.id} block={block} theme={theme} />
      ))}

      <View style={[styles.footerRow, { borderTopColor: theme.border }]}>
        <Pressable
          accessibilityRole="button"
          onPress={() => setShowVoiceScript((prev) => !prev)}
          style={[styles.voiceToggle, { borderColor: theme.border }]}
        >
          <Text style={[styles.voiceToggleText, { color: theme.textPrimary }]}>
            {showVoiceScript ? "Hide Voice Script" : "View Voice Script"}
          </Text>
        </Pressable>
        <Text style={[styles.latencyText, { color: theme.textMuted }]}>
          {dc.metadata.mocked_providers.length > 0
            ? `Mocked: ${dc.metadata.mocked_providers.join(", ")}`
            : dc.metadata.verification_status}
        </Text>
      </View>

      {showVoiceScript ? (
        <View
          style={[
            styles.voiceBox,
            { backgroundColor: theme.background, borderColor: theme.border },
          ]}
        >
          <Text style={[styles.voiceText, { color: theme.textSecondary }]}>
            {dc.voice_script.text}
          </Text>
        </View>
      ) : null}
    </View>
  );
}

function WorkspaceBlockView({
  block,
  theme,
}: {
  block: WorkspaceBlock;
  theme: MonochromeTheme;
}) {
  const c = block.content;
  if (block.type === "heading") {
    return (
      <Text style={[styles.blockHeading, { color: theme.textPrimary }]}>
        {String(c.text ?? "")}
      </Text>
    );
  }
  if (block.type === "assessment_prompt") {
    return (
      <View
        style={[
          styles.innerBox,
          { backgroundColor: theme.background, borderColor: theme.textPrimary },
        ]}
      >
        <Text style={[styles.boxLabel, { color: theme.textMuted }]}>
          OPEN-ENDED DIAGNOSTIC · STEP {String(c.step ?? "")}/{String(c.max_steps ?? "")}
        </Text>
        <Text style={[styles.bodyText, { color: theme.textPrimary }]}>
          {String(c.prompt ?? "")}
        </Text>
        {c.note ? (
          <Text style={[styles.noteText, { color: theme.textMuted }]}>{String(c.note)}</Text>
        ) : null}
      </View>
    );
  }
  if (block.type === "derivation_step") {
    const steps = Array.isArray(c.steps) ? c.steps : [];
    return (
      <View
        style={[
          styles.innerBox,
          { backgroundColor: theme.background, borderColor: theme.border },
        ]}
      >
        <Text style={[styles.boxLabel, { color: theme.textMuted }]}>
          {String(c.title ?? "DERIVATION")}
        </Text>
        {steps.map((step, idx) => (
          <Text key={idx} style={[styles.bodyText, { color: theme.textPrimary }]}>
            {String(step)}
          </Text>
        ))}
      </View>
    );
  }
  if (block.type === "calculation_result") {
    return (
      <View
        style={[
          styles.innerBox,
          { backgroundColor: theme.background, borderColor: theme.statusSuccess },
        ]}
      >
        <Text style={[styles.boxLabel, { color: theme.statusSuccess }]}>
          VERIFIED COMPUTATION · {String(c.method ?? "scipy").toUpperCase()}
        </Text>
        <Text style={[styles.blockHeading, { color: theme.textPrimary }]}>
          {String(c.value ?? "")} {String(c.unit ?? "")}
        </Text>
        <Text style={[styles.noteText, { color: theme.textSecondary }]}>
          {JSON.stringify(c.details ?? {})}
        </Text>
      </View>
    );
  }
  return (
    <Text style={[styles.bodyText, { color: theme.textPrimary }]}>
      {String(c.text ?? JSON.stringify(c))}
    </Text>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1 },
  content: {
    paddingHorizontal: 14,
    paddingVertical: 16,
    alignItems: "center",
  },
  inner: {
    width: "100%",
    maxWidth: 780,
    gap: 14,
  },
  emptyCard: {
    borderWidth: 1,
    borderRadius: 14,
    padding: 18,
    gap: 10,
  },
  emptyEyebrow: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.9,
  },
  emptyTitle: {
    fontSize: 22,
    fontWeight: "800",
  },
  emptyDesc: {
    fontSize: 14,
    lineHeight: 20,
  },
  starterBtn: {
    borderWidth: 1,
    borderRadius: 10,
    padding: 12,
    minHeight: 52,
    gap: 4,
    marginTop: 4,
  },
  starterLabel: {
    fontSize: 11,
    fontWeight: "700",
  },
  starterText: {
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 19,
  },
  userRow: {
    alignItems: "flex-end",
  },
  userBubble: {
    maxWidth: "86%",
    borderRadius: 14,
    paddingHorizontal: 14,
    paddingVertical: 11,
    gap: 6,
  },
  userText: {
    fontSize: 15,
    lineHeight: 21,
  },
  attachChips: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
  },
  attachChip: {
    borderWidth: 1,
    borderRadius: 6,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  attachText: {
    fontSize: 11,
    fontWeight: "600",
  },
  assistantCard: {
    borderWidth: 1,
    borderRadius: 14,
    padding: 14,
    gap: 10,
  },
  streamHeader: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  streamStatusText: {
    fontSize: 12,
    fontWeight: "700",
  },
  metaTopRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    flexWrap: "wrap",
    gap: 8,
  },
  metaTag: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.7,
  },
  blockHeading: {
    fontSize: 17,
    fontWeight: "700",
  },
  bodyText: {
    fontSize: 14,
    lineHeight: 21,
  },
  innerBox: {
    borderWidth: 1,
    borderRadius: 10,
    padding: 12,
    gap: 6,
  },
  boxLabel: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.7,
  },
  noteText: {
    fontSize: 12,
  },
  footerRow: {
    borderTopWidth: StyleSheet.hairlineWidth,
    paddingTop: 10,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: 8,
  },
  voiceToggle: {
    minHeight: 36,
    borderWidth: 1,
    borderRadius: 6,
    paddingHorizontal: 10,
    justifyContent: "center",
  },
  voiceToggleText: {
    fontSize: 12,
    fontWeight: "600",
  },
  latencyText: {
    fontSize: 11,
  },
  voiceBox: {
    borderWidth: 1,
    borderRadius: 8,
    padding: 10,
  },
  voiceText: {
    fontSize: 13,
    lineHeight: 19,
  },
});
