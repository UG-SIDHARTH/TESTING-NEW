import {
  AssessmentEvaluationResult,
  AssessmentFormat,
  Diagram2DSpec,
  DualChannelResponse,
  InterruptContext,
  LearningMode,
  MessageRecord,
  Simulation3DSpec,
  WorkspaceBlock,
} from "@apollon/schemas";
import { router } from "expo-router";
import * as Speech from "expo-speech";
import { useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from "react-native";

import { submitAssessment } from "../../services/brainClient";
import { simulationStore } from "../../store/simulationStore";
import { MonochromeTheme } from "../../theme/tokens";
import { DiagramSvgCanvas } from "../viz/DiagramSvgCanvas";
import { getModeDefinition } from "./modes";

interface MessageListProps {
  theme: MonochromeTheme;
  activeMode: LearningMode;
  conversationId: string | null;
  messages: MessageRecord[];
  streaming: boolean;
  streamStatus: string | null;
  streamDelta: string;
  onUseStarterPrompt: (prompt: string) => void;
  onInterruptBlock: (ctx: InterruptContext) => void;
}

export function MessageList({
  theme,
  activeMode,
  conversationId,
  messages,
  streaming,
  streamStatus,
  streamDelta,
  onUseStarterPrompt,
  onInterruptBlock,
}: MessageListProps) {
  const modeDef = getModeDefinition(activeMode);
  const [speakingMsgId, setSpeakingMsgId] = useState<string | null>(null);

  const toggleSpeak = (msgId: string, text: string) => {
    if (speakingMsgId === msgId) {
      Speech.stop();
      setSpeakingMsgId(null);
      return;
    }
    Speech.stop();
    setSpeakingMsgId(msgId);
    Speech.speak(text, {
      language: "en-US",
      rate: 1.0,
      onDone: () => setSpeakingMsgId((cur) => (cur === msgId ? null : cur)),
      onStopped: () => setSpeakingMsgId((cur) => (cur === msgId ? null : cur)),
      onError: () => setSpeakingMsgId((cur) => (cur === msgId ? null : cur)),
    });
  };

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
              <View style={[styles.userBubble, { backgroundColor: theme.buttonFill }]}>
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
            <AssistantMessageCard
              key={msg.id}
              msg={msg}
              theme={theme}
              conversationId={conversationId}
              isSpeaking={speakingMsgId === msg.id}
              onToggleSpeak={(text) => toggleSpeak(msg.id, text)}
              onInterruptBlock={onInterruptBlock}
            />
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
              <Text style={[styles.bodyText, { color: theme.textPrimary }]}>{streamDelta}</Text>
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
  conversationId,
  isSpeaking,
  onToggleSpeak,
  onInterruptBlock,
}: {
  msg: MessageRecord;
  theme: MonochromeTheme;
  conversationId: string | null;
  isSpeaking: boolean;
  onToggleSpeak: (text: string) => void;
  onInterruptBlock: (ctx: InterruptContext) => void;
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
        <WorkspaceBlockView
          key={block.id}
          block={block}
          theme={theme}
          conversationId={conversationId ?? dc.conversation_id}
          onInterruptBlock={onInterruptBlock}
        />
      ))}

      <View style={[styles.footerRow, { borderTopColor: theme.border }]}>
        <View style={styles.footerButtons}>
          <Pressable
            testID={`tts-play-${msg.id}`}
            accessibilityRole="button"
            onPress={() => onToggleSpeak(dc.voice_script.text)}
            style={[
              styles.voiceToggle,
              {
                borderColor: isSpeaking ? theme.statusSuccess : theme.border,
                backgroundColor: theme.background,
              },
            ]}
          >
            <Text
              style={[
                styles.voiceToggleText,
                { color: isSpeaking ? theme.statusSuccess : theme.textPrimary },
              ]}
            >
              {isSpeaking ? "Stop Audio" : "Listen (TTS)"}
            </Text>
          </Pressable>

          <Pressable
            accessibilityRole="button"
            onPress={() => setShowVoiceScript((prev) => !prev)}
            style={[styles.voiceToggle, { borderColor: theme.border }]}
          >
            <Text style={[styles.voiceToggleText, { color: theme.textPrimary }]}>
              {showVoiceScript ? "Hide Script" : "Voice Script"}
            </Text>
          </Pressable>
        </View>
        <Text style={[styles.latencyText, { color: theme.textMuted }]}>
          {dc.metadata.mocked_providers.length > 0
            ? `${dc.metadata.verification_status} · Mocked: ${dc.metadata.mocked_providers.join(", ")}`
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
  conversationId,
  onInterruptBlock,
}: {
  block: WorkspaceBlock;
  theme: MonochromeTheme;
  conversationId: string;
  onInterruptBlock: (ctx: InterruptContext) => void;
}) {
  const c = block.content;
  const label = block.interruptible_label ?? block.type;

  const triggerInterrupt = (excerpt: string) => {
    onInterruptBlock({
      target_block_id: block.id,
      target_label: label,
      target_type: block.type,
      excerpt: excerpt.slice(0, 300),
      action: "ask",
    });
  };

  if (block.type === "heading") {
    return (
      <Text style={[styles.blockHeading, { color: theme.textPrimary }]}>
        {String(c.text ?? "")}
      </Text>
    );
  }

  if (block.type === "diagram_2d") {
    const diag = c as unknown as Diagram2DSpec;
    return (
      <View
        style={[
          styles.innerBox,
          { backgroundColor: theme.background, borderColor: theme.border },
        ]}
      >
        <View style={styles.blockTopRow}>
          <Text style={[styles.boxLabel, { color: theme.textMuted }]}>INTERACTIVE 2D DIAGRAM</Text>
          <Pressable
            accessibilityRole="button"
            onPress={() => {
              simulationStore.setDiagram(diag);
              router.push("/diagram2d");
            }}
            style={[styles.askChip, { borderColor: theme.textPrimary }]}
          >
            <Text style={[styles.askChipText, { color: theme.textPrimary }]}>
              Open Full Screen (Zoom/Pan)
            </Text>
          </Pressable>
        </View>
        <Text style={[styles.blockHeading, { color: theme.textPrimary }]}>{diag.title}</Text>
        <Text style={[styles.noteText, { color: theme.textSecondary }]}>{diag.subtitle}</Text>
        <DiagramSvgCanvas diagram={diag} theme={theme} interactive={false} />
      </View>
    );
  }

  if (block.type === "simulation_3d") {
    const sim = c as unknown as Simulation3DSpec;
    return (
      <View
        style={[
          styles.innerBox,
          { backgroundColor: theme.background, borderColor: theme.textPrimary },
        ]}
      >
        <View style={styles.blockTopRow}>
          <Text style={[styles.boxLabel, { color: theme.statusSuccess }]}>
            3D SIMULATION · {String(sim.scientific_status ?? "").replace(/_/g, " ").toUpperCase()}
          </Text>
        </View>
        <Text style={[styles.blockHeading, { color: theme.textPrimary }]}>{sim.title}</Text>
        <Text style={[styles.noteText, { color: theme.textSecondary }]}>
          Equation: {sim.governing_equation}
        </Text>
        <Pressable
          testID={`open-sim3d-${sim.sim_type}`}
          accessibilityRole="button"
          onPress={() => {
            simulationStore.setSimulation(sim);
            router.push("/sim3d");
          }}
          style={[styles.assessBtn, { backgroundColor: theme.buttonFill }]}
        >
          <Text style={[styles.assessBtnText, { color: theme.buttonText }]}>
            Launch Interactive 3D Simulation
          </Text>
        </Pressable>
      </View>
    );
  }

  if (block.type === "equation") {
    const vars = Array.isArray(c.variables) ? c.variables : [];
    const latex = String(c.latex ?? "");
    return (
      <View
        style={[
          styles.innerBox,
          { backgroundColor: theme.background, borderColor: theme.textPrimary },
        ]}
      >
        <View style={styles.blockTopRow}>
          <Text style={[styles.boxLabel, { color: theme.textMuted }]}>EQUATION</Text>
          <Pressable
            accessibilityRole="button"
            onPress={() => triggerInterrupt(latex)}
            style={[styles.askChip, { borderColor: theme.border }]}
          >
            <Text style={[styles.askChipText, { color: theme.textPrimary }]}>Ask about equation</Text>
          </Pressable>
        </View>
        <Text style={[styles.equationText, { color: theme.textPrimary }]}>{latex}</Text>
        {vars.map((v, idx) => {
          const item = v as { symbol?: string; meaning?: string; unit?: string };
          return (
            <Text key={idx} style={[styles.noteText, { color: theme.textSecondary }]}>
              • {item.symbol}: {item.meaning} ({item.unit})
            </Text>
          );
        })}
      </View>
    );
  }

  if (block.type === "assessment_prompt") {
    if (c.question_id) {
      return (
        <InteractiveAssessmentBox
          block={block}
          theme={theme}
          conversationId={conversationId}
        />
      );
    }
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
        <View style={styles.blockTopRow}>
          <Text style={[styles.boxLabel, { color: theme.textMuted }]}>
            {String(c.title ?? "DERIVATION")}
          </Text>
          <Pressable
            accessibilityRole="button"
            onPress={() => triggerInterrupt(steps.join(" "))}
            style={[styles.askChip, { borderColor: theme.border }]}
          >
            <Text style={[styles.askChipText, { color: theme.textPrimary }]}>Clarify step</Text>
          </Pressable>
        </View>
        {steps.map((step, idx) => (
          <Text key={idx} style={[styles.bodyText, { color: theme.textPrimary }]}>
            {String(step)}
          </Text>
        ))}
      </View>
    );
  }

  if (block.type === "calculation_result") {
    const valStr = `${String(c.value ?? "")} ${String(c.unit ?? "")}`;
    return (
      <View
        style={[
          styles.innerBox,
          { backgroundColor: theme.background, borderColor: theme.statusSuccess },
        ]}
      >
        <View style={styles.blockTopRow}>
          <Text style={[styles.boxLabel, { color: theme.statusSuccess }]}>
            VERIFIED COMPUTATION · {String(c.method ?? "scipy").toUpperCase()}
          </Text>
          <Pressable
            accessibilityRole="button"
            onPress={() => triggerInterrupt(valStr)}
            style={[styles.askChip, { borderColor: theme.border }]}
          >
            <Text style={[styles.askChipText, { color: theme.textPrimary }]}>Explain number</Text>
          </Pressable>
        </View>
        <Text style={[styles.blockHeading, { color: theme.textPrimary }]}>{valStr}</Text>
        <Text style={[styles.noteText, { color: theme.textSecondary }]}>
          {JSON.stringify(c.details ?? {})}
        </Text>
      </View>
    );
  }

  const textBody = String(c.text ?? JSON.stringify(c));
  return (
    <View style={styles.markdownBlock}>
      <Text style={[styles.bodyText, { color: theme.textPrimary }]}>{textBody}</Text>
      {block.interruptible_label ? (
        <Pressable
          accessibilityRole="button"
          onPress={() => triggerInterrupt(textBody)}
          style={[styles.askInlineChip, { borderColor: theme.border }]}
        >
          <Text style={[styles.askChipText, { color: theme.textMuted }]}>
            Interrupt / Ask about {block.interruptible_label}
          </Text>
        </Pressable>
      ) : null}
    </View>
  );
}

function InteractiveAssessmentBox({
  block,
  theme,
  conversationId,
}: {
  block: WorkspaceBlock;
  theme: MonochromeTheme;
  conversationId: string;
}) {
  const c = block.content;
  const [answer, setAnswer] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<AssessmentEvaluationResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const maxChars = Number(c.max_length_chars ?? 1200);
  const format = String(c.format ?? "short_answer") as AssessmentFormat;

  const handleSubmit = async () => {
    if (!answer.trim() || submitting) {
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const res = await submitAssessment({
        conversation_id: conversationId,
        question_id: String(c.question_id),
        subject: String(c.subject ?? "engineering_science"),
        topic: String(c.topic ?? "Assessment"),
        format,
        answer_text: answer.trim(),
        input_type: "text",
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to grade assessment");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <View
      testID={`assessment-box-${String(c.question_id)}`}
      style={[
        styles.innerBox,
        { backgroundColor: theme.background, borderColor: theme.textPrimary },
      ]}
    >
      <Text style={[styles.boxLabel, { color: theme.textMuted }]}>
        ASSESSMENT ({format.replace(/_/g, " ").toUpperCase()} · MAX {maxChars} CHARS)
      </Text>
      <Text style={[styles.bodyText, { color: theme.textPrimary }]}>{String(c.prompt ?? "")}</Text>

      <TextInput
        value={answer}
        onChangeText={(t) => setAnswer(t.slice(0, maxChars))}
        placeholder={
          c.expected_unit
            ? `Enter solution and reasoning (expected unit: ${String(c.expected_unit)})...`
            : "Write your answer..."
        }
        placeholderTextColor={theme.textMuted}
        multiline
        style={[
          styles.assessInput,
          {
            color: theme.textPrimary,
            backgroundColor: theme.surface,
            borderColor: theme.border,
          },
        ]}
      />

      <Pressable
        accessibilityRole="button"
        onPress={() => {
          void handleSubmit();
        }}
        style={[styles.assessBtn, { backgroundColor: theme.buttonFill }]}
      >
        <Text style={[styles.assessBtnText, { color: theme.buttonText }]}>
          {submitting ? "Evaluating..." : "Submit Assessment"}
        </Text>
      </Pressable>

      {error ? <Text style={[styles.noteText, { color: theme.statusError }]}>{error}</Text> : null}

      {result ? (
        <View
          style={[
            styles.resultBox,
            {
              borderColor: result.passed ? theme.statusSuccess : theme.statusWarning,
              backgroundColor: theme.surface,
            },
          ]}
        >
          <Text
            style={[
              styles.boxLabel,
              { color: result.passed ? theme.statusSuccess : theme.statusWarning },
            ]}
          >
            SCORE: {Math.round(result.score * 100)}% ({result.passed ? "PASSED" : "NEEDS REVIEW"})
          </Text>
          <Text style={[styles.noteText, { color: theme.textPrimary }]}>{result.feedback}</Text>
          <Text style={[styles.noteText, { color: theme.textMuted }]}>
            Cognitive Profile Updated: {result.updated_profile.current_knowledge_level}
          </Text>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  scroll: { flex: 1 },
  content: { paddingHorizontal: 14, paddingVertical: 16, alignItems: "center" },
  inner: { width: "100%", maxWidth: 780, gap: 14 },
  emptyCard: { borderWidth: 1, borderRadius: 14, padding: 18, gap: 10 },
  emptyEyebrow: { fontSize: 11, fontWeight: "700", letterSpacing: 0.9 },
  emptyTitle: { fontSize: 22, fontWeight: "800" },
  emptyDesc: { fontSize: 14, lineHeight: 20 },
  starterBtn: { borderWidth: 1, borderRadius: 10, padding: 12, minHeight: 52, gap: 4, marginTop: 4 },
  starterLabel: { fontSize: 11, fontWeight: "700" },
  starterText: { fontSize: 14, fontWeight: "600", lineHeight: 19 },
  userRow: { alignItems: "flex-end" },
  userBubble: { maxWidth: "86%", borderRadius: 14, paddingHorizontal: 14, paddingVertical: 11, gap: 6 },
  userText: { fontSize: 15, lineHeight: 21 },
  attachChips: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  attachChip: { borderWidth: 1, borderRadius: 6, paddingHorizontal: 8, paddingVertical: 3 },
  attachText: { fontSize: 11, fontWeight: "600" },
  assistantCard: { borderWidth: 1, borderRadius: 14, padding: 14, gap: 10 },
  streamHeader: { flexDirection: "row", alignItems: "center", gap: 8 },
  streamStatusText: { fontSize: 12, fontWeight: "700" },
  metaTopRow: { flexDirection: "row", justifyContent: "space-between", flexWrap: "wrap", gap: 8 },
  metaTag: { fontSize: 11, fontWeight: "700", letterSpacing: 0.7 },
  blockHeading: { fontSize: 17, fontWeight: "700" },
  bodyText: { fontSize: 14, lineHeight: 21 },
  innerBox: { borderWidth: 1, borderRadius: 10, padding: 12, gap: 6 },
  blockTopRow: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 8, flexWrap: "wrap" },
  boxLabel: { fontSize: 11, fontWeight: "700", letterSpacing: 0.7 },
  equationText: { fontSize: 15, fontWeight: "700", paddingVertical: 4 },
  noteText: { fontSize: 12, lineHeight: 17 },
  askChip: { minHeight: 32, borderWidth: 1, borderRadius: 6, paddingHorizontal: 8, justifyContent: "center" },
  askInlineChip: { alignSelf: "flex-start", minHeight: 32, borderWidth: 1, borderRadius: 6, paddingHorizontal: 8, justifyContent: "center", marginTop: 4 },
  askChipText: { fontSize: 11, fontWeight: "600" },
  markdownBlock: { gap: 4 },
  assessInput: { minHeight: 74, borderWidth: 1, borderRadius: 8, padding: 10, fontSize: 14, textAlignVertical: "top" },
  assessBtn: { minHeight: 44, borderRadius: 8, alignItems: "center", justifyContent: "center" },
  assessBtnText: { fontSize: 13, fontWeight: "700" },
  resultBox: { borderWidth: 1, borderRadius: 8, padding: 10, gap: 4 },
  footerRow: { borderTopWidth: StyleSheet.hairlineWidth, paddingTop: 10, flexDirection: "row", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 },
  footerButtons: { flexDirection: "row", gap: 8 },
  voiceToggle: { minHeight: 36, borderWidth: 1, borderRadius: 6, paddingHorizontal: 10, justifyContent: "center" },
  voiceToggleText: { fontSize: 12, fontWeight: "600" },
  latencyText: { fontSize: 11 },
  voiceBox: { borderWidth: 1, borderRadius: 8, padding: 10 },
  voiceText: { fontSize: 13, lineHeight: 19 },
});
