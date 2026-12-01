import { CognitiveProfile } from "@apollon/schemas";
import { router } from "expo-router";
import { useCallback, useEffect, useState } from "react";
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

import { deleteCognitiveProfile, listCognitiveProfiles } from "../services/brainClient";
import { getMonochromeTheme } from "../theme/tokens";

export default function CognitiveProfileScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);

  const [profiles, setProfiles] = useState<CognitiveProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const items = await listCognitiveProfiles();
      setProfiles(items);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to load cognitive profiles");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    listCognitiveProfiles()
      .then((items) => {
        if (!cancelled) {
          setProfiles(items);
          setLoading(false);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setErrorMsg(err instanceof Error ? err.message : "Failed to load profiles");
          setLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const handleDelete = async (subject: string) => {
    await deleteCognitiveProfile(subject);
    await reload();
  };

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.container}>
          <View style={styles.header}>
            <Pressable
              accessibilityRole="button"
              onPress={() => router.back()}
              style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
            >
              <Text style={[styles.backText, { color: theme.textPrimary }]}>← AI Tutor</Text>
            </Pressable>
            <Text style={[styles.title, { color: theme.textPrimary }]}>Cognitive Profiles</Text>
          </View>

          <Text style={[styles.subtitle, { color: theme.textSecondary }]}>
            Subject-isolated learning profiles evolve from diagnostics and assessments. Deleting
            a subject clears only that subject&apos;s stored history.
          </Text>

          {loading ? <ActivityIndicator color={theme.textPrimary} /> : null}
          {errorMsg ? <Text style={[styles.error, { color: theme.statusError }]}>{errorMsg}</Text> : null}

          {!loading && profiles.length === 0 ? (
            <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <Text style={[styles.cardTitle, { color: theme.textPrimary }]}>
                No Subject Profiles Recorded Yet
              </Text>
              <Text style={[styles.meta, { color: theme.textSecondary }]}>
                Complete a Masterclass diagnostic interview or submit an end-of-lecture assessment
                to generate your subject-specific profile.
              </Text>
            </View>
          ) : null}

          {profiles.map((p) => (
            <View
              key={p.profile_id}
              style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}
            >
              <View style={styles.cardHeader}>
                <Text style={[styles.cardTitle, { color: theme.textPrimary }]}>
                  {p.subject.replace(/_/g, " ").toUpperCase()}
                </Text>
                <Text style={[styles.badge, { color: theme.textSecondary }]}>
                  {p.current_knowledge_level.toUpperCase()} · {p.preferred_explanation_depth}
                </Text>
              </View>

              <Text style={[styles.meta, { color: theme.textSecondary }]}>
                Mastered: {p.mastered_concepts.length > 0 ? p.mastered_concepts.join(", ") : "none yet"}
              </Text>
              <Text style={[styles.meta, { color: theme.textSecondary }]}>
                Knowledge Gaps:{" "}
                {p.exact_knowledge_gaps.length > 0
                  ? p.exact_knowledge_gaps.map((g) => g.topic).join(", ")
                  : "none detected"}
              </Text>
              <Text style={[styles.meta, { color: theme.textSecondary }]}>
                Assessments Completed: {p.assessment_results.length} · Lessons:{" "}
                {p.previously_completed_lessons.length}
              </Text>

              <Pressable
                accessibilityRole="button"
                onPress={() => {
                  void handleDelete(p.subject);
                }}
                style={[styles.deleteBtn, { borderColor: theme.statusError }]}
              >
                <Text style={[styles.deleteText, { color: theme.statusError }]}>
                  Delete {p.subject.replace(/_/g, " ")} History
                </Text>
              </Pressable>
            </View>
          ))}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1 },
  scrollContent: { padding: 16, alignItems: "center" },
  container: { width: "100%", maxWidth: 720, gap: 14 },
  header: { flexDirection: "row", alignItems: "center", gap: 12 },
  backBtn: {
    minHeight: 44,
    paddingHorizontal: 14,
    borderWidth: 1,
    borderRadius: 10,
    justifyContent: "center",
  },
  backText: { fontSize: 14, fontWeight: "700" },
  title: { fontSize: 20, fontWeight: "800" },
  subtitle: { fontSize: 13, lineHeight: 19 },
  error: { fontSize: 13, fontWeight: "600" },
  card: { borderWidth: 1, borderRadius: 12, padding: 16, gap: 8 },
  cardHeader: { flexDirection: "row", justifyContent: "space-between", flexWrap: "wrap", gap: 8 },
  cardTitle: { fontSize: 15, fontWeight: "700" },
  badge: { fontSize: 11, fontWeight: "700" },
  meta: { fontSize: 13, lineHeight: 18 },
  deleteBtn: {
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
    marginTop: 6,
  },
  deleteText: { fontSize: 13, fontWeight: "700" },
});
