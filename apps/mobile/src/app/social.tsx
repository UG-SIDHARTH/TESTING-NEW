import { router } from "expo-router";
import { useState } from "react";
import { Pressable, StyleSheet, Text, TextInput, View, useColorScheme } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { getMonochromeTheme } from "../theme/tokens";

export default function SocialPlaceholderScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const [search, setSearch] = useState("");

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <View style={styles.container}>
        <View style={styles.header}>
          <Pressable
            accessibilityRole="button"
            onPress={() => router.back()}
            style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
          >
            <Text style={[styles.backText, { color: theme.textPrimary }]}>← AI Tutor</Text>
          </Pressable>
          <Text style={[styles.title, { color: theme.textPrimary }]}>Academic Social</Text>
        </View>

        <TextInput
          value={search}
          onChangeText={setSearch}
          placeholder="Search by unique username or user ID..."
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

        <View style={[styles.emptyBox, { backgroundColor: theme.surface, borderColor: theme.border }]}>
          <Text style={[styles.emptyTitle, { color: theme.textPrimary }]}>
            No Conversations Yet
          </Text>
          <Text style={[styles.emptyDesc, { color: theme.textSecondary }]}>
            APOLLON keeps your AI learning history strictly separate from academic social chats
            and never seeds fake users. Real-time messaging, 200-member study groups, and complete
            learning-session sharing launch in Phase 6.
          </Text>
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1 },
  container: { flex: 1, padding: 16, gap: 14, maxWidth: 720, width: "100%", alignSelf: "center" },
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
  searchInput: { minHeight: 46, borderWidth: 1, borderRadius: 10, paddingHorizontal: 12, fontSize: 14 },
  emptyBox: { borderWidth: 1, borderRadius: 12, padding: 18, gap: 8 },
  emptyTitle: { fontSize: 16, fontWeight: "700" },
  emptyDesc: { fontSize: 13, lineHeight: 19 },
});
