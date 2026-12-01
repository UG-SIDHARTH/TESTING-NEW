import { Diagram2DAnnotation } from "@apollon/schemas";
import { router } from "expo-router";
import { useState } from "react";
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { DiagramSvgCanvas } from "../features/viz/DiagramSvgCanvas";
import { simulationStore, useSimulationStore } from "../store/simulationStore";
import { getMonochromeTheme } from "../theme/tokens";

export default function FullScreenDiagramScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const { activeDiagram } = useSimulationStore();

  const [zoom, setZoom] = useState(1);
  const [selectedAnn, setSelectedAnn] = useState<Diagram2DAnnotation | null>(
    activeDiagram?.annotations[0] ?? null
  );

  if (!activeDiagram) {
    return (
      <SafeAreaView style={[styles.safeArea, { backgroundColor: theme.background }]}>
        <View style={styles.emptyWrap}>
          <Text style={[styles.title, { color: theme.textPrimary }]}>No 2D Diagram Selected</Text>
          <Pressable
            accessibilityRole="button"
            onPress={() => router.back()}
            style={[styles.btn, { backgroundColor: theme.buttonFill }]}
          >
            <Text style={[styles.btnText, { color: theme.buttonText }]}>← Back to Lecture</Text>
          </Pressable>
        </View>
      </SafeAreaView>
    );
  }

  const handleAskAboutAnnotation = () => {
    if (!selectedAnn) {
      return;
    }
    simulationStore.setPendingInterrupt({
      target_block_id: activeDiagram.diagram_id,
      target_label: `${selectedAnn.label} (${selectedAnn.symbol})`,
      target_type: "diagram_2d",
      excerpt: selectedAnn.description,
      action: "ask",
    });
    router.back();
  };

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.container}>
          <View style={styles.topRow}>
            <Pressable
              accessibilityRole="button"
              onPress={() => router.back()}
              style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.backText, { color: theme.textPrimary }]}>← Lecture</Text>
            </Pressable>
            <View style={styles.titleCol}>
              <Text style={[styles.title, { color: theme.textPrimary }]}>{activeDiagram.title}</Text>
              <Text style={[styles.subtitle, { color: theme.textSecondary }]}>
                {activeDiagram.subtitle}
              </Text>
            </View>
          </View>

          <View style={styles.zoomBar}>
            <Pressable
              accessibilityRole="button"
              onPress={() => setZoom((z) => Math.max(0.75, Number((z - 0.25).toFixed(2))))}
              style={[styles.zoomBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.zoomText, { color: theme.textPrimary }]}>Zoom -</Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              onPress={() => setZoom(1)}
              style={[styles.zoomBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.zoomText, { color: theme.textPrimary }]}>
                Reset ({Math.round(zoom * 100)}%)
              </Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              onPress={() => setZoom((z) => Math.min(3.5, Number((z + 0.25).toFixed(2))))}
              style={[styles.zoomBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.zoomText, { color: theme.textPrimary }]}>Zoom +</Text>
            </Pressable>
          </View>

          <DiagramSvgCanvas
            diagram={activeDiagram}
            theme={theme}
            interactive
            externalScale={zoom}
            selectedAnnotationId={selectedAnn?.id ?? null}
            onSelectAnnotation={(ann) => setSelectedAnn(ann)}
          />

          <Text style={[styles.hint, { color: theme.textMuted }]}>
            Pinch, drag to pan, double-tap to reset, or tap any plotted point to inspect & ask AI.
          </Text>

          <View style={styles.annList}>
            {activeDiagram.annotations.map((ann) => {
              const active = selectedAnn?.id === ann.id;
              return (
                <Pressable
                  key={ann.id}
                  accessibilityRole="button"
                  onPress={() => setSelectedAnn(ann)}
                  style={[
                    styles.annChip,
                    {
                      borderColor: active ? theme.textPrimary : theme.border,
                      backgroundColor: active ? theme.surfaceElevated : theme.surface,
                    },
                  ]}
                >
                  <Text style={[styles.annChipText, { color: theme.textPrimary }]}>
                    {ann.symbol} · {ann.label}
                  </Text>
                </Pressable>
              );
            })}
          </View>

          {selectedAnn ? (
            <View style={[styles.inspector, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <Text style={[styles.inspectorTitle, { color: theme.textPrimary }]}>
                {selectedAnn.label} ({selectedAnn.symbol}
                {selectedAnn.unit ? `, ${selectedAnn.unit}` : ""})
              </Text>
              <Text style={[styles.inspectorDesc, { color: theme.textSecondary }]}>
                {selectedAnn.description}
              </Text>
              <Pressable
                testID="ask-about-annotation-button"
                accessibilityRole="button"
                onPress={handleAskAboutAnnotation}
                style={[styles.btn, { backgroundColor: theme.buttonFill }]}
              >
                <Text style={[styles.btnText, { color: theme.buttonText }]}>
                  Ask AI About This Component
                </Text>
              </Pressable>
            </View>
          ) : null}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1 },
  scrollContent: { padding: 16, alignItems: "center" },
  container: { width: "100%", maxWidth: 820, gap: 12 },
  emptyWrap: { flex: 1, justifyContent: "center", alignItems: "center", padding: 24, gap: 16 },
  topRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  backBtn: {
    minHeight: 44,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderRadius: 10,
    justifyContent: "center",
  },
  backText: { fontSize: 14, fontWeight: "700" },
  titleCol: { flex: 1 },
  title: { fontSize: 18, fontWeight: "800" },
  subtitle: { fontSize: 13 },
  zoomBar: { flexDirection: "row", gap: 8 },
  zoomBtn: {
    flex: 1,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  zoomText: { fontSize: 13, fontWeight: "700" },
  hint: { fontSize: 12 },
  annList: { flexDirection: "row", flexWrap: "wrap", gap: 8 },
  annChip: {
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    justifyContent: "center",
  },
  annChipText: { fontSize: 13, fontWeight: "600" },
  inspector: { borderWidth: 1, borderRadius: 12, padding: 14, gap: 8 },
  inspectorTitle: { fontSize: 15, fontWeight: "700" },
  inspectorDesc: { fontSize: 13, lineHeight: 19 },
  btn: { minHeight: 46, borderRadius: 8, alignItems: "center", justifyContent: "center", paddingHorizontal: 16 },
  btnText: { fontSize: 14, fontWeight: "700" },
});
