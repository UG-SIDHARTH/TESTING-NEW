import { SocialProfileView } from "@apollon/schemas";
import { router, useLocalSearchParams } from "expo-router";
import { useEffect, useState } from "react";
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
  useColorScheme,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  followUser,
  getSocialProfile,
  openDirectChat,
  unfollowUser,
  updateMyProfile,
} from "../services/brainClient";
import { useAuthStore } from "../store/authStore";
import { getMonochromeTheme } from "../theme/tokens";

export default function UserProfileScreen() {
  const colorScheme = useColorScheme();
  const theme = getMonochromeTheme(colorScheme);
  const { id } = useLocalSearchParams<{ id?: string }>();
  const { user } = useAuthStore();

  const [profile, setProfile] = useState<SocialProfileView | null>(null);
  const [editing, setEditing] = useState(false);
  const [bioDraft, setBioDraft] = useState("");
  const [descDraft, setDescDraft] = useState("");
  const [statusDraft, setStatusDraft] = useState("");
  const [eduDraft, setEduDraft] = useState("");
  const [resDraft, setResDraft] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    const target = id || user?.username;
    if (!target) {
      return;
    }
    let cancelled = false;
    getSocialProfile(target)
      .then((p) => {
        if (!cancelled) {
          setProfile(p);
          setBioDraft(p.bio);
          setDescDraft(p.description);
          setStatusDraft(p.academic_status);
          setEduDraft(p.educational_interests.join(", "));
          setResDraft(p.research_interests.join(", "));
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) {
          setErrorMsg(err instanceof Error ? err.message : "Failed to load profile");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [id, user?.username]);

  const isOwn = Boolean(user && profile && user.id === profile.user_id);

  const handleToggleFollow = async () => {
    if (!profile) {
      return;
    }
    const updated = profile.is_following
      ? await unfollowUser(profile.user_id)
      : await followUser(profile.user_id);
    setProfile(updated);
  };

  const handleMessage = async () => {
    if (!profile) {
      return;
    }
    const chat = await openDirectChat(profile.user_id);
    router.push({ pathname: "/chat_room", params: { id: chat.id, title: chat.title } });
  };

  const handleSave = async () => {
    const updated = await updateMyProfile({
      bio: bioDraft,
      description: descDraft,
      academic_status: statusDraft,
      educational_interests: eduDraft.split(",").map((s) => s.trim()).filter(Boolean),
      research_interests: resDraft.split(",").map((s) => s.trim()).filter(Boolean),
    });
    setProfile(updated);
    setEditing(false);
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
            <Text style={[styles.title, { color: theme.textPrimary }]}>Academic Profile</Text>
          </View>

          {errorMsg ? <Text style={[styles.err, { color: theme.statusError }]}>{errorMsg}</Text> : null}
          {!profile && !errorMsg ? <ActivityIndicator color={theme.textPrimary} /> : null}

          {profile ? (
            <View style={[styles.card, { backgroundColor: theme.surface, borderColor: theme.border }]}>
              <Text style={[styles.name, { color: theme.textPrimary }]}>{profile.display_name}</Text>
              <Text style={[styles.meta, { color: theme.textMuted }]}>
                @{profile.username} · ID: {profile.user_id}
              </Text>
              <Text style={[styles.meta, { color: theme.textSecondary }]}>
                Status: {profile.academic_status}
              </Text>
              <Text style={[styles.meta, { color: theme.textPrimary }]}>
                {profile.followers_count} Followers · {profile.following_count} Following
              </Text>

              {!editing ? (
                <>
                  <Text style={[styles.body, { color: theme.textPrimary }]}>
                    {profile.bio || "No biography added yet."}
                  </Text>
                  <Text style={[styles.meta, { color: theme.textSecondary }]}>
                    {profile.description || "No detailed academic description."}
                  </Text>
                  <Text style={[styles.meta, { color: theme.textSecondary }]}>
                    Educational Interests:{" "}
                    {profile.educational_interests.join(", ") || "None listed"}
                  </Text>
                  <Text style={[styles.meta, { color: theme.textSecondary }]}>
                    Research Interests: {profile.research_interests.join(", ") || "None listed"}
                  </Text>
                </>
              ) : (
                <View style={styles.editCol}>
                  <TextInput
                    value={statusDraft}
                    onChangeText={setStatusDraft}
                    placeholder="Academic status"
                    placeholderTextColor={theme.textMuted}
                    style={[styles.input, { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border }]}
                  />
                  <TextInput
                    value={bioDraft}
                    onChangeText={setBioDraft}
                    placeholder="Short bio"
                    placeholderTextColor={theme.textMuted}
                    style={[styles.input, { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border }]}
                  />
                  <TextInput
                    value={descDraft}
                    onChangeText={setDescDraft}
                    placeholder="Detailed description"
                    placeholderTextColor={theme.textMuted}
                    multiline
                    style={[styles.input, { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border }]}
                  />
                  <TextInput
                    value={eduDraft}
                    onChangeText={setEduDraft}
                    placeholder="Educational interests (comma-separated)"
                    placeholderTextColor={theme.textMuted}
                    style={[styles.input, { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border }]}
                  />
                  <TextInput
                    value={resDraft}
                    onChangeText={setResDraft}
                    placeholder="Research interests (comma-separated)"
                    placeholderTextColor={theme.textMuted}
                    style={[styles.input, { color: theme.textPrimary, backgroundColor: theme.background, borderColor: theme.border }]}
                  />
                </View>
              )}

              <View style={styles.btnRow}>
                {isOwn ? (
                  editing ? (
                    <Pressable
                      accessibilityRole="button"
                      onPress={() => {
                        void handleSave();
                      }}
                      style={[styles.primaryBtn, { flex: 1, backgroundColor: theme.buttonFill }]}
                    >
                      <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>Save Profile</Text>
                    </Pressable>
                  ) : (
                    <Pressable
                      accessibilityRole="button"
                      onPress={() => setEditing(true)}
                      style={[styles.primaryBtn, { flex: 1, backgroundColor: theme.buttonFill }]}
                    >
                      <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>Edit Profile</Text>
                    </Pressable>
                  )
                ) : (
                  <>
                    <Pressable
                      accessibilityRole="button"
                      onPress={() => {
                        void handleToggleFollow();
                      }}
                      style={[styles.primaryBtn, { flex: 1, backgroundColor: theme.buttonFill }]}
                    >
                      <Text style={[styles.primaryBtnText, { color: theme.buttonText }]}>
                        {profile.is_following ? "Unfollow" : "Follow"}
                      </Text>
                    </Pressable>
                    <Pressable
                      accessibilityRole="button"
                      onPress={() => {
                        void handleMessage();
                      }}
                      style={[styles.secondaryBtn, { flex: 1, borderColor: theme.border }]}
                    >
                      <Text style={[styles.backText, { color: theme.textPrimary }]}>Message</Text>
                    </Pressable>
                  </>
                )}
              </View>
            </View>
          ) : null}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1 },
  scroll: { padding: 16, alignItems: "center" },
  container: { width: "100%", maxWidth: 680, gap: 14 },
  topRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  backBtn: { minHeight: 44, paddingHorizontal: 14, borderWidth: 1, borderRadius: 10, justifyContent: "center" },
  backText: { fontSize: 14, fontWeight: "700" },
  title: { fontSize: 20, fontWeight: "800" },
  err: { fontSize: 12, fontWeight: "600" },
  card: { borderWidth: 1, borderRadius: 12, padding: 16, gap: 10 },
  name: { fontSize: 22, fontWeight: "800" },
  meta: { fontSize: 13, lineHeight: 18 },
  body: { fontSize: 14, lineHeight: 20 },
  editCol: { gap: 8 },
  input: { minHeight: 44, borderWidth: 1, borderRadius: 8, paddingHorizontal: 12, paddingVertical: 8, fontSize: 14 },
  btnRow: { flexDirection: "row", gap: 10, marginTop: 6 },
  primaryBtn: { minHeight: 46, borderRadius: 8, alignItems: "center", justifyContent: "center" },
  primaryBtnText: { fontSize: 14, fontWeight: "700" },
  secondaryBtn: { minHeight: 46, borderWidth: 1, borderRadius: 8, alignItems: "center", justifyContent: "center" },
});
