import { HealthRoundtripResponse } from "@apollon/schemas";
import { router } from "expo-router";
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

export default function HealthCheckScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const apiUrl = getApiBaseUrl();

  const [echoInput, setEchoInput] = useState("apollon-phase2-ok");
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
    fetchHealthRoundtrip("apollon-phase2-ok")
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

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === "ios" ? "padding" : undefined}
      >
        <ScrollView contentContainerStyle={styles.scrollContent} keyboardShouldPersistTaps="handled">
          <View style={styles.container}>
            <View style={styles.topRow}>
              <Pressable
                accessibilityRole="button"
                onPress={() => router.back()}
                style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
              >
                <Text style={[styles.backText, { color: theme.textPrimary }]}>← Back</Text>
              </Pressable>
              <Text style={[styles.title, { color: theme.textPrimary }]}>System Health</Text>
            </View>

            <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <View style={styles.cardHeader}>
                <Text style={[styles.cardTitle, { color: theme.textPrimary }]}>
                  Brain & Database Round Trip
                </Text>
                <Text style={[styles.statusText, { color: statusColor }]}>
                  {errorMsg ? "DISCONNECTED" : (health?.status ?? "CHECKING").toUpperCase()}
                </Text>
              </View>

              <Text style={[styles.metaLine, { color: theme.textSecondary }]}>
                Endpoint: {apiUrl}/api/v1/health/roundtrip
              </Text>

              {loading && !health ? <ActivityIndicator color={theme.textPrimary} /> : null}
              {errorMsg ? (
                <Text style={[styles.errorText, { color: theme.statusError }]}>{errorMsg}</Text>
              ) : null}

              {health ? (
                <View style={styles.metrics}>
                  <Text style={[styles.metaLine, { color: theme.textPrimary }]}>
                    Database: {health.database.dialect} · {health.database.tables_count} tables (
                    {health.alembic_revision ?? "none"})
                  </Text>
                  <Text style={[styles.metaLine, { color: theme.textPrimary }]}>
                    Round-Trip Echo: {health.roundtrip_echo}
                  </Text>
                </View>
              ) : null}

              <TextInput
                value={echoInput}
                onChangeText={setEchoInput}
                placeholder="Echo payload"
                placeholderTextColor={theme.textMuted}
                style={[
                  styles.input,
                  {
                    color: theme.textPrimary,
                    backgroundColor: theme.inputBackground,
                    borderColor: theme.border,
                  },
                ]}
              />

              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  void handleManualCheck(echoInput);
                }}
                style={[styles.primaryBtn, { backgroundColor: theme.buttonFill }]}
              >
                <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>
                  {loading ? "Verifying..." : "Verify Backend Round Trip"}
                </Text>
              </Pressable>
            </View>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  safeArea: { flex: 1 },
  scrollContent: { padding: 16, alignItems: "center" },
  container: { width: "100%", maxWidth: 720, gap: 16 },
  topRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  backBtn: {
    minHeight: 44,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderRadius: 10,
    justifyContent: "center",
  },
  backText: { fontSize: 14, fontWeight: "700" },
  title: { fontSize: 20, fontWeight: "800" },
  card: { borderWidth: 1, borderRadius: 12, padding: 16, gap: 12 },
  cardHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  cardTitle: { fontSize: 16, fontWeight: "700" },
  statusText: { fontSize: 12, fontWeight: "700" },
  metaLine: { fontSize: 13 },
  errorText: { fontSize: 13, fontWeight: "600" },
  metrics: { gap: 6 },
  input: { minHeight: 46, borderWidth: 1, borderRadius: 8, paddingHorizontal: 12, fontSize: 14 },
  primaryBtn: { minHeight: 48, borderRadius: 8, alignItems: "center", justifyContent: "center" },
  primaryBtnText: { fontSize: 14, fontWeight: "700" },
});
