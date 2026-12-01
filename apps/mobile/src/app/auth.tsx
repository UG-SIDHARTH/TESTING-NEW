import { router } from "expo-router";
import { useState } from "react";
import {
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

import { loginUser, registerUser } from "../services/brainClient";
import { authStore, useAuthStore } from "../store/authStore";
import { getMonochromeTheme } from "../theme/tokens";

export default function AuthScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const { user } = useAuthStore();

  const [mode, setMode] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [academicStatus, setAcademicStatus] = useState("Engineering Student");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async () => {
    setSubmitting(true);
    setErrorMsg(null);
    try {
      if (mode === "register") {
        const res = await registerUser({
          username: username.trim(),
          email: email.trim(),
          password,
          display_name: displayName.trim() || username.trim(),
          academic_status: academicStatus.trim(),
        });
        authStore.setSession(res.access_token, res.user);
      } else {
        const res = await loginUser({
          username_or_email: username.trim(),
          password,
        });
        authStore.setSession(res.access_token, res.user);
      }
      router.replace("/social");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <SafeAreaView
      style={[styles.safeArea, { backgroundColor: theme.background }]}
      edges={["top", "bottom", "left", "right"]}
    >
      <KeyboardAvoidingView
        style={styles.flex}
        behavior={Platform.OS === "ios" ? "padding" : undefined}
      >
        <ScrollView contentContainerStyle={styles.scroll} keyboardShouldPersistTaps="handled">
          <View style={styles.container}>
            <View style={styles.topRow}>
              <Pressable
                accessibilityRole="button"
                onPress={() => router.back()}
                style={[styles.backBtn, { borderColor: theme.border, backgroundColor: theme.surface }]}
              >
                <Text style={[styles.backText, { color: theme.textPrimary }]}>← Back</Text>
              </Pressable>
              <Text style={[styles.title, { color: theme.textPrimary }]}>APOLLON Account</Text>
            </View>

            {user ? (
              <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
                <Text style={[styles.cardTitle, { color: theme.textPrimary }]}>
                  Signed in as @{user.username}
                </Text>
                <Text style={[styles.meta, { color: theme.textSecondary }]}>
                  {user.display_name} · {user.email}
                </Text>
                <Pressable
                  accessibilityRole="button"
                  onPress={() =>
                    router.push({ pathname: "/user_profile", params: { id: user.username } })
                  }
                  style={[styles.primaryBtn, { backgroundColor: theme.buttonFill }]}
                >
                  <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>
                    View & Edit My Profile
                  </Text>
                </Pressable>
                <Pressable
                  accessibilityRole="button"
                  onPress={() => authStore.clearSession()}
                  style={[styles.secondaryBtn, { borderColor: theme.statusError }]}
                >
                  <Text style={[styles.secondaryText, { color: theme.statusError }]}>Sign Out</Text>
                </Pressable>
              </View>
            ) : (
              <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
                <View style={styles.tabRow}>
                  {(["login", "register"] as const).map((tab) => {
                    const active = mode === tab;
                    return (
                      <Pressable
                        key={tab}
                        accessibilityRole="button"
                        onPress={() => setMode(tab)}
                        style={[
                          styles.tabBtn,
                          {
                            borderColor: active ? theme.textPrimary : theme.border,
                            backgroundColor: active ? theme.buttonFill : theme.background,
                          },
                        ]}
                      >
                        <Text
                          style={[
                            styles.tabText,
                            { color: active ? theme.buttonText : theme.textPrimary },
                          ]}
                        >
                          {tab === "login" ? "Sign In" : "Register"}
                        </Text>
                      </Pressable>
                    );
                  })}
                </View>

                {errorMsg ? (
                  <Text style={[styles.err, { color: theme.statusError }]}>{errorMsg}</Text>
                ) : null}

                <TextInput
                  testID="auth-username"
                  value={username}
                  onChangeText={setUsername}
                  placeholder={mode === "login" ? "Username or Email" : "Unique username (e.g. e_noether)"}
                  placeholderTextColor={theme.textMuted}
                  autoCapitalize="none"
                  style={[
                    styles.input,
                    { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border },
                  ]}
                />

                {mode === "register" ? (
                  <>
                    <TextInput
                      testID="auth-email"
                      value={email}
                      onChangeText={setEmail}
                      placeholder="Academic Email"
                      placeholderTextColor={theme.textMuted}
                      autoCapitalize="none"
                      keyboardType="email-address"
                      style={[
                        styles.input,
                        { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border },
                      ]}
                    />
                    <TextInput
                      testID="auth-display-name"
                      value={displayName}
                      onChangeText={setDisplayName}
                      placeholder="Display Name"
                      placeholderTextColor={theme.textMuted}
                      style={[
                        styles.input,
                        { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border },
                      ]}
                    />
                    <TextInput
                      value={academicStatus}
                      onChangeText={setAcademicStatus}
                      placeholder="Academic Status (e.g. Aerospace Undergraduate)"
                      placeholderTextColor={theme.textMuted}
                      style={[
                        styles.input,
                        { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border },
                      ]}
                    />
                  </>
                ) : null}

                <TextInput
                  testID="auth-password"
                  value={password}
                  onChangeText={setPassword}
                  placeholder="Password (min 8 characters)"
                  placeholderTextColor={theme.textMuted}
                  secureTextEntry
                  style={[
                    styles.input,
                    { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border },
                  ]}
                />

                <Pressable
                  testID="auth-submit"
                  accessibilityRole="button"
                  onPress={() => {
                    void handleSubmit();
                  }}
                  style={[styles.primaryBtn, { backgroundColor: theme.buttonFill }]}
                >
                  <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>
                    {submitting
                      ? "Please wait..."
                      : mode === "login"
                        ? "Sign In"
                        : "Create Account"}
                  </Text>
                </Pressable>
              </View>
            )}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  safeArea: { flex: 1 },
  scroll: { padding: 16, alignItems: "center" },
  container: { width: "100%", maxWidth: 520, gap: 14 },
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
  cardTitle: { fontSize: 17, fontWeight: "700" },
  meta: { fontSize: 13 },
  tabRow: { flexDirection: "row", gap: 8 },
  tabBtn: {
    flex: 1,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  tabText: { fontSize: 14, fontWeight: "700" },
  err: { fontSize: 12, fontWeight: "600" },
  input: {
    minHeight: 46,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    fontSize: 14,
  },
  primaryBtn: {
    minHeight: 48,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  primaryBtnText: { fontSize: 14, fontWeight: "700" },
  secondaryBtn: {
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  secondaryText: { fontSize: 14, fontWeight: "700" },
});
