import { Modal, Pressable, StyleSheet, Text, View } from "react-native";

import { MonochromeTheme } from "../../theme/tokens";

interface OptionsMenuModalProps {
  visible: boolean;
  theme: MonochromeTheme;
  visualsEnabled: boolean;
  onClose: () => void;
  onNewConversation: () => void;
  onCopyConversation: () => void;
  onShareConversation: () => void;
  onOpenSocialChat: () => void;
  onOpenProfile: () => void;
  onOpenAuth: () => void;
  onOpenSimLab: () => void;
  onToggleVisuals: () => void;
  onOpenHealth: () => void;
}

export function OptionsMenuModal({
  visible,
  theme,
  visualsEnabled,
  onClose,
  onNewConversation,
  onCopyConversation,
  onShareConversation,
  onOpenSocialChat,
  onOpenProfile,
  onOpenAuth,
  onOpenSimLab,
  onToggleVisuals,
  onOpenHealth,
}: OptionsMenuModalProps) {
  const actions = [
    { id: "new", label: "New Conversation", onPress: onNewConversation },
    { id: "copy", label: "Copy Conversation", onPress: onCopyConversation },
    { id: "share", label: "Share Conversation", onPress: onShareConversation },
    { id: "simlab", label: "3D Simulation Lab", onPress: onOpenSimLab },
    { id: "profile", label: "Cognitive Profile", onPress: onOpenProfile },
    { id: "social", label: "Open Social Chat", onPress: onOpenSocialChat },
    { id: "auth", label: "Account / Sign In", onPress: onOpenAuth },
    {
      id: "visuals",
      label: `Visualizations: ${visualsEnabled ? "On" : "Off"}`,
      onPress: onToggleVisuals,
    },
    { id: "health", label: "System Health Round Trip", onPress: onOpenHealth },
  ];

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <Pressable style={styles.backdrop} onPress={onClose}>
        <View
          testID="options-menu-modal"
          style={[
            styles.menu,
            { backgroundColor: theme.background, borderColor: theme.border },
          ]}
        >
          {actions.map((act) => (
            <Pressable
              key={act.id}
              testID={`menu-action-${act.id}`}
              accessibilityRole="button"
              onPress={() => {
                onClose();
                act.onPress();
              }}
              style={({ pressed }) => [
                styles.menuRow,
                {
                  borderBottomColor: theme.border,
                  backgroundColor: pressed ? theme.surfaceElevated : theme.background,
                },
              ]}
            >
              <Text style={[styles.menuText, { color: theme.textPrimary }]}>{act.label}</Text>
            </Pressable>
          ))}
        </View>
      </Pressable>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.3)",
    alignItems: "flex-end",
    paddingTop: 58,
    paddingRight: 16,
  },
  menu: {
    width: 240,
    borderWidth: 1,
    borderRadius: 12,
    overflow: "hidden",
  },
  menuRow: {
    minHeight: 48,
    paddingHorizontal: 14,
    justifyContent: "center",
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  menuText: {
    fontSize: 14,
    fontWeight: "600",
  },
});
