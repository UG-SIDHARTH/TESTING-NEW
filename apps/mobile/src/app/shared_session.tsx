import {
  Diagram2DSpec,
  DualChannelResponse,
  SharedSessionView,
  Simulation3DSpec,
} from "@apollon/schemas";
import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { DiagramSvgCanvas } from "../features/viz/DiagramSvgCanvas";
import { getSharedSession } from "../services/brainClient";
import { simulationStore } from "../store/simulationStore";
import { getMonochromeTheme } from "../theme/tokens";

interface SnapshotMessage {
  id: string;
  role: string;
  raw_text: string;
  dual_channel?: DualChannelResponse | null;
}

export default function SharedSessionExplorerScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const { id } = useLocalSearchParams<{ id?: string }>();

  const [view, setView] = useState<SharedSessionView | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!id) {
      return;
    }
    let cancelled = false;
    getSharedSession(id)
      .then((res) => {
        if (!cancelled) {
          setView(res);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setErrorMsg(err instanceof Error ? err.message : "Access denied or missing session");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  const snap = (view?.snapshot ?? {}) as {
    conversation?: { title?: string; mode?: string; subject?: string };
    messages?: SnapshotMessage[];
  };

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.container}>
          <View style={styles.topRow}>
            <Pressable
              accessibilityRole="button"
              onPress={() => router.back()}
              style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.backText, { color: theme.textPrimary }]}>← Back</Text>
            </Pressable>
            <Text style={[styles.title, { color: theme.textPrimary }]}>
              Shared Session (Read-Only)
            </Text>
          </View>

          {errorMsg ? <Text style={[styles.err, { color: theme.statusError }]}>{errorMsg}</Text> : null}
          {!view && !errorMsg ? <ActivityIndicator color={theme.textPrimary} /> : null}

          {view ? (
            <>
              <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
                <Text style={[styles.badge, { color: theme.textMuted }]}>
                  SHARED BY @{view.owner_username} · READ-ONLY EXPLORATION
                </Text>
                <Text style={[styles.heading, { color: theme.textPrimary }]}>
                  {snap.conversation?.title || "Shared Learning Session"}
                </Text>
                <Text style={[styles.meta, { color: theme.textSecondary }]}>
                  Mode: {snap.conversation?.mode?.toUpperCase()} · Subject:{" "}
                  {snap.conversation?.subject || "General"}
                </Text>
              </View>

              {(snap.messages ?? []).map((msg) => (
                <View
                  key={msg.id}
                  style={[
                    styles.card,
                    {
                      backgroundColor: msg.role === "user" ? theme.surfaceElevated : theme.surface,
                      borderColor: theme.border,
                    },
                  ]}
                >
                  <Text style={[styles.badge, { color: theme.textMuted }]}>
                    {msg.role === "user" ? "STUDENT PROMPT" : "APOLLON LECTURE"}
                  </Text>
                  <Text style={[styles.body, { color: theme.textPrimary }]}>{msg.raw_text}</Text>

                  {(msg.dual_channel?.visual_workspace.blocks ?? []).map((blk) => {
                    if (blk.type === "diagram_2d") {
                      const diag = blk.content as unknown as Diagram2DSpec;
                      return (
                        <View key={blk.id} style={styles.vizBlock}>
                          <DiagramSvgCanvas diagram={diag} theme={theme} interactive={false} />
                          <Pressable
                            accessibilityRole="button"
                            onPress={() => {
                              simulationStore.setDiagram(diag);
                              router.push("/diagram2d");
                            }}
                            style={[styles.exploreBtn, { borderColor: theme.textPrimary }]}
                          >
                            <Text style={[styles.exploreText, { color: theme.textPrimary }]}>
                              Explore 2D Diagram Full Screen
                            </Text>
                          </Pressable>
                        </View>
                      );
                    }
                    if (blk.type === "simulation_3d") {
                      const sim = blk.content as unknown as Simulation3DSpec;
                      return (
                        <Pressable
                          key={blk.id}
                          accessibilityRole="button"
                          onPress={() => {
                            simulationStore.setSimulation(sim);
                            router.push("/sim3d");
                          }}
                          style={[styles.exploreBtn, { backgroundColor: theme.buttonFill }]}
                        >
                          <Text style={[styles.exploreText, { color: theme.buttonText }]}>
                            Restore & Explore 3D Simulation ({sim.title})
                          </Text>
                        </Pressable>
                      );
                    }
                    return null;
                  })}
                </View>
              ))}
            </>
          ) : null}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1 },
  scroll: { padding: 16, alignItems: "center" },
  container: { width: "100%", maxWidth: 780, gap: 12 },
  topRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  backBtn: { minHeight: 44, paddingHorizontal: 14, borderWidth: 1, borderRadius: 10, justifyContent: "center" },
  backText: { fontSize: 14, fontWeight: "700" },
  title: { fontSize: 18, fontWeight: "800" },
  err: { fontSize: 13, fontWeight: "600" },
  card: { borderWidth: 1, borderRadius: 12, padding: 14, gap: 8 },
  badge: { fontSize: 11, fontWeight: "700", letterSpacing: 0.7 },
  heading: { fontSize: 18, fontWeight: "800" },
  meta: { fontSize: 13 },
  body: { fontSize: 14, lineHeight: 20 },
  vizBlock: { gap: 8, marginTop: 4 },
  exploreBtn: { minHeight: 44, borderWidth: 1, borderRadius: 8, alignItems: "center", justifyContent: "center", paddingHorizontal: 12 },
  exploreText: { fontSize: 13, fontWeight: "700" },
});
