import { SimulationType } from "@apollon/schemas";
import { router } from "expo-router";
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

import { ThreeSurface } from "../features/viz/ThreeSurface";
import { computeSimulation, getApiBaseUrl, listSimulationExamples } from "../services/brainClient";
import { simulationStore, useSimulationStore } from "../store/simulationStore";
import { getMonochromeTheme } from "../theme/tokens";

const SIM_OPTIONS: { type: SimulationType; label: string }[] = [
  { type: "projectile_motion", label: "Projectile" },
  { type: "two_body_orbit", label: "2-Body Orbit" },
  { type: "vector_field", label: "Vector Field" },
];

export default function FullScreenSimulationScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const {
    activeSimulation,
    manimAsset,
    playbackProgress,
    isPlaying,
    selectedObjectId,
  } = useSimulationStore();

  const [computing, setComputing] = useState(false);
  const [renderingManim, setRenderingManim] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Load verified examples on first visit if store has no active simulation
  useEffect(() => {
    if (activeSimulation) {
      return;
    }
    let cancelled = false;
    listSimulationExamples()
      .then((examples) => {
        if (!cancelled && examples.length > 0) {
          simulationStore.setSimulation(examples[0].sim_3d, examples[0].diagram_2d);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setErrorMsg(err instanceof Error ? err.message : "Failed to load verified simulation");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [activeSimulation]);

  // Playback loop advancing normalized timeline 0..1
  useEffect(() => {
    if (!isPlaying || !activeSimulation) {
      return;
    }
    const timer = setInterval(() => {
      const cur = simulationStore.getState().playbackProgress;
      const next = cur >= 0.99 ? 0 : cur + 0.015;
      simulationStore.setPlayback(next);
    }, 60);
    return () => clearInterval(timer);
  }, [isPlaying, activeSimulation]);

  const handleSwitchSim = async (simType: SimulationType) => {
    setComputing(true);
    setErrorMsg(null);
    try {
      const res = await computeSimulation({ sim_type: simType, params: {}, render_manim: false });
      simulationStore.setSimulation(res.sim_3d, res.diagram_2d);
      simulationStore.setManimAsset(null);
      simulationStore.setPlayback(0, true);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Simulation compute failed");
    } finally {
      setComputing(false);
    }
  };

  const handleAdjustParameter = async (key: string, nextVal: number) => {
    if (!activeSimulation || computing) {
      return;
    }
    const paramMap: Record<string, number> = {};
    for (const p of activeSimulation.parameters) {
      paramMap[p.key] = p.key === key ? nextVal : p.value;
    }
    setComputing(true);
    setErrorMsg(null);
    try {
      const res = await computeSimulation({
        sim_type: activeSimulation.sim_type,
        params: paramMap,
        render_manim: false,
      });
      simulationStore.setSimulation(res.sim_3d, res.diagram_2d);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Recomputation failed");
    } finally {
      setComputing(false);
    }
  };

  const handleRenderManim = async () => {
    if (!activeSimulation || renderingManim) {
      return;
    }
    const paramMap: Record<string, number> = {};
    for (const p of activeSimulation.parameters) {
      paramMap[p.key] = p.value;
    }
    setRenderingManim(true);
    setErrorMsg(null);
    try {
      const res = await computeSimulation({
        sim_type: activeSimulation.sim_type,
        params: paramMap,
        render_manim: true,
      });
      simulationStore.setManimAsset(res.manim_asset ?? null);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Manim render failed");
    } finally {
      setRenderingManim(false);
    }
  };

  const selectedObj = activeSimulation?.objects.find((o) => o.id === selectedObjectId) ?? null;

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <ScrollView contentContainerStyle={styles.scroll}>
        <View style={styles.container}>
          {/* Header & Exit */}
          <View style={styles.topRow}>
            <Pressable
              testID="exit-sim3d-button"
              accessibilityRole="button"
              onPress={() => router.back()}
              style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.backText, { color: theme.textPrimary }]}>← Lecture</Text>
            </Pressable>
            <View style={styles.titleCol}>
              <Text style={[styles.title, { color: theme.textPrimary }]}>
                {activeSimulation?.title ?? "3D Simulation Surface"}
              </Text>
              {activeSimulation ? (
                <Text style={[styles.statusBadge, { color: theme.statusSuccess }]}>
                  {activeSimulation.scientific_status.replace(/_/g, " ").toUpperCase()} ·{" "}
                  {activeSimulation.verification_method}
                </Text>
              ) : null}
            </View>
          </View>

          {/* Verified Sim Switcher */}
          <View style={styles.switchRow}>
            {SIM_OPTIONS.map((opt) => {
              const active = activeSimulation?.sim_type === opt.type;
              return (
                <Pressable
                  key={opt.type}
                  accessibilityRole="button"
                  onPress={() => {
                    void handleSwitchSim(opt.type);
                  }}
                  style={[
                    styles.switchBtn,
                    {
                      borderColor: active ? theme.textPrimary : theme.border,
                      backgroundColor: active ? theme.buttonFill : theme.surface,
                    },
                  ]}
                >
                  <Text
                    style={[
                      styles.switchText,
                      { color: active ? theme.buttonText : theme.textPrimary },
                    ]}
                  >
                    {opt.label}
                  </Text>
                </Pressable>
              );
            })}
          </View>

          {errorMsg ? <Text style={[styles.err, { color: theme.statusError }]}>{errorMsg}</Text> : null}

          {/* Dedicated Three.js Surface */}
          {activeSimulation ? (
            <View style={[styles.canvasBox, { borderColor: theme.border }]}>
              <ThreeSurface
                simulation={activeSimulation}
                playbackProgress={playbackProgress}
                selectedObjectId={selectedObjectId}
                isDark={theme.scheme === "dark"}
                onSelectObject={(id) => simulationStore.setSelectedObject(id)}
              />
            </View>
          ) : (
            <View style={styles.loadingBox}>
              <ActivityIndicator color={theme.textPrimary} />
            </View>
          )}

          {/* Playback & Timeline Scrub Controls */}
          {activeSimulation ? (
            <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <View style={styles.playbackRow}>
                <Pressable
                  testID="sim-play-pause"
                  accessibilityRole="button"
                  onPress={() => simulationStore.setPlayback(playbackProgress, !isPlaying)}
                  style={[styles.ctrlBtn, { backgroundColor: theme.buttonFill }]}
                >
                  <Text style={[styles.ctrlBtnText, { color: theme.buttonText }]}>
                    {isPlaying ? "Pause" : "Play"}
                  </Text>
                </Pressable>

                <Pressable
                  testID="sim-restart"
                  accessibilityRole="button"
                  onPress={() => simulationStore.setPlayback(0, true)}
                  style={[styles.ctrlBtn, { borderColor: theme.border, borderWidth: 1 }]}
                >
                  <Text style={[styles.ctrlBtnText, { color: theme.textPrimary }]}>Restart</Text>
                </Pressable>

                <Pressable
                  accessibilityRole="button"
                  onPress={() => simulationStore.setPlayback(playbackProgress - 0.1, false)}
                  style={[styles.ctrlBtn, { borderColor: theme.border, borderWidth: 1 }]}
                >
                  <Text style={[styles.ctrlBtnText, { color: theme.textPrimary }]}>-10%</Text>
                </Pressable>

                <Pressable
                  accessibilityRole="button"
                  onPress={() => simulationStore.setPlayback(playbackProgress + 0.1, false)}
                  style={[styles.ctrlBtn, { borderColor: theme.border, borderWidth: 1 }]}
                >
                  <Text style={[styles.ctrlBtnText, { color: theme.textPrimary }]}>+10%</Text>
                </Pressable>
              </View>

              <Text style={[styles.meta, { color: theme.textSecondary }]}>
                Timeline: {Math.round(playbackProgress * 100)}% (
                {(playbackProgress * activeSimulation.duration_sec).toFixed(2)}s /{" "}
                {activeSimulation.duration_sec.toFixed(2)}s) · Drag to orbit, scroll/pinch to zoom,
                right-drag to pan, tap 3D objects to inspect.
              </Text>
            </View>
          ) : null}

          {/* Equation & Computed Metrics + Object Inspector */}
          {activeSimulation ? (
            <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <Text style={[styles.cardTitle, { color: theme.textPrimary }]}>
                Governing Equation: {activeSimulation.governing_equation}
              </Text>
              <Text style={[styles.meta, { color: theme.textSecondary }]}>
                {activeSimulation.explanation}
              </Text>
              <Text style={[styles.metrics, { color: theme.textPrimary }]}>
                SciPy Metrics:{" "}
                {Object.entries(activeSimulation.computed_metrics)
                  .map(([k, v]) => `${k}=${v}`)
                  .join(" · ")}
              </Text>
              {selectedObj ? (
                <View style={[styles.objBox, { borderColor: theme.border, backgroundColor: theme.background }]}>
                  <Text style={[styles.objTitle, { color: theme.textPrimary }]}>
                    Selected Object: {selectedObj.name}
                  </Text>
                  <Text style={[styles.meta, { color: theme.textSecondary }]}>
                    {Object.entries(selectedObj.properties)
                      .map(([k, v]) => `${k}: ${v}`)
                      .join(" · ")}
                  </Text>
                </View>
              ) : null}
            </View>
          ) : null}

          {/* Equation-Bound Parameter Sliders */}
          {activeSimulation ? (
            <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <Text style={[styles.cardTitle, { color: theme.textPrimary }]}>
                Equation-Bound Parameters {computing ? "(Recomputing via SciPy...)" : ""}
              </Text>
              {activeSimulation.parameters.map((param) => (
                <View key={param.key} style={[styles.paramRow, { borderTopColor: theme.border }]}>
                  <View style={styles.paramInfo}>
                    <Text style={[styles.paramLabel, { color: theme.textPrimary }]}>
                      {param.label} ({param.symbol}): {param.value} {param.unit}
                    </Text>
                    <Text style={[styles.paramEq, { color: theme.textMuted }]}>
                      {param.governing_equation}
                    </Text>
                  </View>
                  <View style={styles.paramBtns}>
                    <Pressable
                      testID={`param-dec-${param.key}`}
                      accessibilityRole="button"
                      onPress={() => {
                        const next = Math.max(
                          param.min_val,
                          Number((param.value - param.step * 2).toFixed(4))
                        );
                        void handleAdjustParameter(param.key, next);
                      }}
                      style={[styles.stepBtn, { borderColor: theme.border }]}
                    >
                      <Text style={[styles.stepBtnText, { color: theme.textPrimary }]}>-</Text>
                    </Pressable>
                    <Pressable
                      testID={`param-inc-${param.key}`}
                      accessibilityRole="button"
                      onPress={() => {
                        const next = Math.min(
                          param.max_val,
                          Number((param.value + param.step * 2).toFixed(4))
                        );
                        void handleAdjustParameter(param.key, next);
                      }}
                      style={[styles.stepBtn, { borderColor: theme.border }]}
                    >
                      <Text style={[styles.stepBtnText, { color: theme.textPrimary }]}>+</Text>
                    </Pressable>
                  </View>
                </View>
              ))}
            </View>
          ) : null}

          {/* Manim Render Pipeline Trigger */}
          {activeSimulation ? (
            <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  void handleRenderManim();
                }}
                style={[styles.manimBtn, { backgroundColor: theme.buttonFill }]}
              >
                <Text style={[styles.ctrlBtnText, { color: theme.buttonText }]}>
                  {renderingManim
                    ? "Rendering Manim Animation (MP4)..."
                    : "Render Manim Explanatory Animation"}
                </Text>
              </Pressable>

              {manimAsset ? (
                <View style={styles.manimMeta}>
                  <Text style={[styles.meta, { color: theme.textPrimary }]}>
                    Manim Status: {manimAsset.status.toUpperCase()} ({manimAsset.engine_used})
                  </Text>
                  {manimAsset.video_url ? (
                    <Text style={[styles.meta, { color: theme.statusSuccess }]}>
                      Asset URL: {getApiBaseUrl()}
                      {manimAsset.video_url}
                    </Text>
                  ) : null}
                  {manimAsset.note ? (
                    <Text style={[styles.meta, { color: theme.textSecondary }]}>
                      {manimAsset.note}
                    </Text>
                  ) : null}
                </View>
              ) : null}
            </View>
          ) : null}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1 },
  scroll: { padding: 14, alignItems: "center" },
  container: { width: "100%", maxWidth: 880, gap: 12 },
  topRow: { flexDirection: "row", alignItems: "center", gap: 10 },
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
  statusBadge: { fontSize: 11, fontWeight: "700" },
  switchRow: { flexDirection: "row", gap: 8 },
  switchBtn: {
    flex: 1,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  switchText: { fontSize: 13, fontWeight: "700" },
  err: { fontSize: 12, fontWeight: "600" },
  canvasBox: { borderWidth: 1, borderRadius: 12, overflow: "hidden", height: 340 },
  loadingBox: { height: 220, justifyContent: "center", alignItems: "center" },
  card: { borderWidth: 1, borderRadius: 12, padding: 14, gap: 10 },
  cardTitle: { fontSize: 14, fontWeight: "700" },
  playbackRow: { flexDirection: "row", gap: 8, flexWrap: "wrap" },
  ctrlBtn: {
    minHeight: 44,
    minWidth: 74,
    borderRadius: 8,
    paddingHorizontal: 14,
    alignItems: "center",
    justifyContent: "center",
  },
  ctrlBtnText: { fontSize: 13, fontWeight: "700" },
  meta: { fontSize: 12, lineHeight: 17 },
  metrics: { fontSize: 12, fontWeight: "700" },
  objBox: { borderWidth: 1, borderRadius: 8, padding: 10, gap: 4 },
  objTitle: { fontSize: 13, fontWeight: "700" },
  paramRow: {
    borderTopWidth: StyleSheet.hairlineWidth,
    paddingTop: 10,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 10,
  },
  paramInfo: { flex: 1, gap: 2 },
  paramLabel: { fontSize: 13, fontWeight: "700" },
  paramEq: { fontSize: 11 },
  paramBtns: { flexDirection: "row", gap: 6 },
  stepBtn: {
    minWidth: 44,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  stepBtnText: { fontSize: 18, fontWeight: "700" },
  manimBtn: { minHeight: 46, borderRadius: 8, alignItems: "center", justifyContent: "center" },
  manimMeta: { gap: 4 },
});
