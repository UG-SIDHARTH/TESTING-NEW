import { HealthRoundtripResponse } from "@apollon/schemas";
import { useCallback, useEffect, useState } from "react";
import {
  ActivityIndicator,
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

import { fetchHealthRoundtrip, getApiBaseUrl } from "../services/brainClient";
import { getMonochromeTheme } from "../theme/tokens";

const MODE_PREVIEWS = [
  { key: "masterclass", label: "Masterclass", strategy: "STUDY" },
  { key: "quick", label: "Quick", strategy: "INSTANT" },
  { key: "theory", label: "Theory", strategy: "ASK (Non-Visual)" },
  { key: "direct", label: "Direct", strategy: "STUDY (No Diagnostic)" },
] as const;

export default function PhaseOneHomeScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const apiUrl = getApiBaseUrl();

  const [echoInput, setEchoInput] = useState("apollon-phase1-ok");
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthRoundtripResponse | null>(null);

  const handleManualCheck = useCallback(async (echoValue: string) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const payload = await fetchHealthRoundtrip(echoValue);
      setHealth(payload);
    } catch (err) {
      setHealth(null);
      setErrorMsg(err instanceof Error ? err.message : "Failed to reach APOLLON Brain");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetchHealthRoundtrip("apollon-phase1-ok")
      .then((payload) => {
        if (!cancelled) {
          setHealth(payload);
          setErrorMsg(null);
          setLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setHealth(null);
          setErrorMsg(err instanceof Error ? err.message : "Failed to reach APOLLON Brain");
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const statusColor = errorMsg
    ? theme.statusError
    : health?.status === "ok"
      ? theme.statusSuccess
      : theme.statusWarning;

  const statusLabel = errorMsg
    ? "DISCONNECTED"
    : loading && !health
      ? "CHECKING"
      : (health?.status ?? "UNKNOWN").toUpperCase();

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === "ios" ? "padding" : undefined}
      >
        <ScrollView
          contentContainerStyle={styles.scrollContent}
          keyboardShouldPersistTaps="handled"
        >
          <View style={styles.container}>
            {/* Brand Header */}
            <View style={styles.headerRow}>
              <View style={styles.headerTextWrap}>
                <Text style={[styles.brandEyebrow, { color: theme.textMuted }]}>
                  PHASE 1 · MONOREPO FOUNDATION
                </Text>
                <Text style={[styles.brandTitle, { color: theme.textPrimary }]}>
                  APOLLON
                </Text>
                <Text style={[styles.brandSubtitle, { color: theme.textSecondary }]}>
                  Adaptive Scientific AI Tutor & Academic Collaboration
                </Text>
              </View>
              <View
                style={[
                  styles.themeBadge,
                  { borderColor: theme.border, backgroundColor: theme.surface },
                ]}
              >
                <Text style={[styles.themeBadgeText, { color: theme.textPrimary }]}>
                  OS: {theme.scheme.toUpperCase()}
                </Text>
              </View>
            </View>

            {/* Health Round-Trip Card */}
            <View
              testID="health-card"
              style={[
                styles.card,
                { backgroundColor: theme.surface, borderColor: theme.border },
              ]}
            >
              <View style={styles.cardHeader}>
                <Text style={[styles.cardTitle, { color: theme.textPrimary }]}>
                  Brain & Database Round Trip
                </Text>
                <View style={styles.statusPill}>
                  <View style={[styles.statusDot, { backgroundColor: statusColor }]} />
                  <Text
                    testID="health-status-label"
                    style={[styles.statusText, { color: statusColor }]}
                  >
                    {statusLabel}
                  </Text>
                </View>
              </View>

              <Text style={[styles.metaLine, { color: theme.textSecondary }]}>
                Endpoint: {apiUrl}/api/v1/health/roundtrip
              </Text>

              {loading && !health ? (
                <View style={styles.loadingBox}>
                  <ActivityIndicator color={theme.textPrimary} />
                  <Text style={[styles.metaLine, { color: theme.textSecondary }]}>
                    Running live health check against FastAPI & SQLite...
                  </Text>
                </View>
              ) : null}

              {errorMsg ? (
                <View
                  style={[
                    styles.errorBox,
                    { borderColor: theme.statusError, backgroundColor: theme.surfaceElevated },
                  ]}
                >
                  <Text style={[styles.errorText, { color: theme.statusError }]}>
                    {errorMsg}
                  </Text>
                </View>
              ) : null}

              {health ? (
                <View style={styles.metricsGrid}>
                  <MetricRow
                    label="Service"
                    value={`${health.service} (${health.environment})`}
                    theme={theme}
                  />
                  <MetricRow
                    label="Database"
                    value={`${health.database.dialect} · ${health.database.connected ? "connected" : "offline"} · ${health.database.tables_count} tables`}
                    theme={theme}
                  />
                  <MetricRow
                    label="Alembic Revision"
                    value={health.alembic_revision ?? "none"}
                    theme={theme}
                  />
                  <MetricRow
                    label="Schema Contract"
                    value={`v${health.schema_contract_version}`}
                    theme={theme}
                  />
                  <MetricRow
                    label="Round-Trip Echo"
                    value={health.roundtrip_echo}
                    theme={theme}
                  />

                  <View style={[styles.checksSection, { borderTopColor: theme.border }]}>
                    {Object.entries(health.checks).map(([key, passed]) => (
                      <View key={key} style={styles.checkRow}>
                        <Text style={[styles.checkKey, { color: theme.textSecondary }]}>
                          {key}
                        </Text>
                        <Text
                          style={[
                            styles.checkVal,
                            { color: passed ? theme.statusSuccess : theme.statusError },
                          ]}
                        >
                          {passed ? "PASS" : "FAIL"}
                        </Text>
                      </View>
                    ))}
                  </View>
                </View>
              ) : null}

              {/* Interactive Echo Test */}
              <View style={styles.controlsBlock}>
                <Text style={[styles.inputLabel, { color: theme.textSecondary }]}>
                  Test Round-Trip Echo Payload
                </Text>
                <TextInput
                  testID="echo-input"
                  accessibilityLabel="Echo payload"
                  value={echoInput}
                  onChangeText={setEchoInput}
                  placeholder="Enter round-trip echo string"
                  placeholderTextColor={theme.textMuted}
                  style={[
                    styles.input,
                    {
                      color: theme.textPrimary,
                      backgroundColor: theme.inputBackground,
                      borderColor: theme.border,
                    },
                  ]}
                  autoCapitalize="none"
                  autoCorrect={false}
                />
                <Pressable
                  testID="verify-button"
                  accessibilityRole="button"
                  accessibilityLabel="Verify Backend Round Trip"
                  onPress={() => {
                    void handleManualCheck(echoInput);
                  }}
                  style={({ pressed }) => [
                    styles.primaryButton,
                    {
                      backgroundColor: theme.buttonFill,
                      opacity: pressed || loading ? 0.8 : 1,
                    },
                  ]}
                >
                  <Text style={[styles.primaryButtonText, { color: theme.buttonText }]}>
                    {loading ? "Verifying..." : "Verify Backend Round Trip"}
                  </Text>
                </Pressable>
              </View>
            </View>

            {/* Phase 2 Preview Architecture Card */}
            <View
              style={[
                styles.card,
                { backgroundColor: theme.surface, borderColor: theme.border },
              ]}
            >
              <Text style={[styles.cardTitle, { color: theme.textPrimary }]}>
                Planned Learning Modes (Phase 2)
              </Text>
              <Text style={[styles.metaLine, { color: theme.textSecondary }]}>
                Each user mode maps deterministically to a backend Brain strategy:
              </Text>
              <View style={styles.modeList}>
                {MODE_PREVIEWS.map((item) => (
                  <View
                    key={item.key}
                    style={[
                      styles.modeChip,
                      {
                        borderColor: theme.border,
                        backgroundColor: theme.surfaceElevated,
                      },
                    ]}
                  >
                    <Text style={[styles.modeName, { color: theme.textPrimary }]}>
                      {item.label}
                    </Text>
                    <Text style={[styles.modeStrategy, { color: theme.textMuted }]}>
                      {item.strategy}
                    </Text>
                  </View>
                ))}
              </View>
            </View>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

function MetricRow({
  label,
  value,
  theme,
}: {
  label: string;
  value: string;
  theme: ReturnType<typeof getMonochromeTheme>;
}) {
  return (
    <View style={styles.metricRow}>
      <Text style={[styles.metricLabel, { color: theme.textMuted }]}>{label}</Text>
      <Text style={[styles.metricValue, { color: theme.textPrimary }]}>{value}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  safeArea: { flex: 1 },
  scrollContent: {
    paddingHorizontal: 16,
    paddingVertical: 20,
    alignItems: "center",
  },
  container: {
    width: "100%",
    maxWidth: 720,
    gap: 16,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: 12,
  },
  headerTextWrap: {
    flex: 1,
    gap: 4,
  },
  brandEyebrow: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 1.2,
  },
  brandTitle: {
    fontSize: 28,
    fontWeight: "800",
    letterSpacing: 1.5,
  },
  brandSubtitle: {
    fontSize: 14,
    lineHeight: 20,
  },
  themeBadge: {
    borderWidth: 1,
    borderRadius: 6,
    paddingHorizontal: 10,
    paddingVertical: 6,
  },
  themeBadgeText: {
    fontSize: 11,
    fontWeight: "700",
    letterSpacing: 0.6,
  },
  card: {
    borderWidth: 1,
    borderRadius: 12,
    padding: 16,
    gap: 12,
  },
  cardHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 8,
    flexWrap: "wrap",
  },
  cardTitle: {
    fontSize: 17,
    fontWeight: "700",
  },
  statusPill: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  statusText: {
    fontSize: 12,
    fontWeight: "700",
    letterSpacing: 0.8,
  },
  metaLine: {
    fontSize: 13,
    lineHeight: 18,
  },
  loadingBox: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingVertical: 8,
  },
  errorBox: {
    borderWidth: 1,
    borderRadius: 8,
    padding: 12,
  },
  errorText: {
    fontSize: 13,
    fontWeight: "600",
  },
  metricsGrid: {
    gap: 8,
  },
  metricRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: 12,
  },
  metricLabel: {
    fontSize: 13,
    flexShrink: 0,
  },
  metricValue: {
    fontSize: 13,
    fontWeight: "600",
    textAlign: "right",
    flex: 1,
  },
  checksSection: {
    borderTopWidth: 1,
    paddingTop: 10,
    marginTop: 4,
    gap: 6,
  },
  checkRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  checkKey: {
    fontSize: 13,
  },
  checkVal: {
    fontSize: 12,
    fontWeight: "700",
    letterSpacing: 0.6,
  },
  controlsBlock: {
    gap: 10,
    marginTop: 4,
  },
  inputLabel: {
    fontSize: 12,
    fontWeight: "600",
  },
  input: {
    minHeight: 48,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    fontSize: 15,
  },
  primaryButton: {
    minHeight: 48,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 16,
  },
  primaryButtonText: {
    fontSize: 15,
    fontWeight: "700",
  },
  modeList: {
    gap: 8,
  },
  modeChip: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 10,
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  modeName: {
    fontSize: 14,
    fontWeight: "700",
  },
  modeStrategy: {
    fontSize: 12,
    fontWeight: "600",
  },
});
