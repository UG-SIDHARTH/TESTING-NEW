import { LearningMode } from "@apollon/schemas";
import { Modal, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";

import { MonochromeTheme } from "../../theme/tokens";
import { LEARNING_MODES } from "./modes";

interface ModeSelectorModalProps {
  visible: boolean;
  theme: MonochromeTheme;
  selectedMode: LearningMode;
  declaredLevel: string;
  onChangeDeclaredLevel: (val: string) => void;
  onSelectMode: (mode: LearningMode) => void;
  onClose: () => void;
}

export function ModeSelectorModal({
  visible,
  theme,
  selectedMode,
  declaredLevel,
  onChangeDeclaredLevel,
  onSelectMode,
  onClose,
}: ModeSelectorModalProps) {
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <Pressable style={styles.flex} onPress={onClose} />
        <View
          testID="mode-selector-modal"
          style={[
            styles.sheet,
            { backgroundColor: theme.background, borderColor: theme.border },
          ]}
        >
          <View style={styles.header}>
            <Text style={[styles.title, { color: theme.textPrimary }]}>
              Select Learning Mode
            </Text>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Close Mode Selector"
              onPress={onClose}
              style={[styles.closeBtn, { borderColor: theme.border }]}
            >
              <Text style={[styles.closeText, { color: theme.textPrimary }]}>Done</Text>
            </Pressable>
          </View>

          <ScrollView contentContainerStyle={styles.list}>
            {LEARNING_MODES.map((item) => {
              const active = item.id === selectedMode;
              return (
                <Pressable
                  key={item.id}
                  testID={`mode-option-${item.id}`}
                  accessibilityRole="button"
                  accessibilityState={{ selected: active }}
                  onPress={() => {
                    onSelectMode(item.id);
                    if (item.id !== "direct") {
                      onClose();
                    }
                  }}
                  style={[
                    styles.card,
                    {
                      backgroundColor: active ? theme.surfaceElevated : theme.surface,
                      borderColor: active ? theme.textPrimary : theme.border,
                    },
                  ]}
                >
                  <View style={styles.cardTop}>
                    <Text style={[styles.modeName, { color: theme.textPrimary }]}>
                      {item.label}
                    </Text>
                    <Text style={[styles.strategyTag, { color: theme.textSecondary }]}>
                      {active ? `ACTIVE · ${item.strategyLabel}` : item.strategyLabel}
                    </Text>
                  </View>
                  <Text style={[styles.summary, { color: theme.textSecondary }]}>
                    {item.summary}
                  </Text>
                </Pressable>
              );
            })}

            {selectedMode === "direct" ? (
              <View style={styles.declaredBlock}>
                <Text style={[styles.declaredLabel, { color: theme.textSecondary }]}>
                  Declared Background Level (optional, used by Direct Mode)
                </Text>
                <TextInput
                  testID="declared-level-input"
                  value={declaredLevel}
                  onChangeText={onChangeDeclaredLevel}
                  placeholder="e.g., Undergraduate physics, comfortable with ODEs"
                  placeholderTextColor={theme.textMuted}
                  style={[
                    styles.declaredInput,
                    {
                      color: theme.textPrimary,
                      backgroundColor: theme.surface,
                      borderColor: theme.border,
                    },
                  ]}
                />
              </View>
            ) : null}
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  backdrop: {
    flex: 1,
    justifyContent: "flex-end",
    backgroundColor: "rgba(0,0,0,0.45)",
  },
  sheet: {
    borderTopWidth: 1,
    borderLeftWidth: 1,
    borderRightWidth: 1,
    borderTopLeftRadius: 16,
    borderTopRightRadius: 16,
    maxHeight: "82%",
    paddingTop: 16,
    paddingHorizontal: 16,
    paddingBottom: 24,
    gap: 12,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  title: {
    fontSize: 18,
    fontWeight: "700",
  },
  closeBtn: {
    minHeight: 44,
    minWidth: 64,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 12,
  },
  closeText: {
    fontSize: 14,
    fontWeight: "700",
  },
  list: {
    gap: 10,
    paddingBottom: 12,
  },
  card: {
    borderWidth: 1,
    borderRadius: 12,
    padding: 14,
    minHeight: 72,
    gap: 6,
  },
  cardTop: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    gap: 8,
    flexWrap: "wrap",
  },
  modeName: {
    fontSize: 16,
    fontWeight: "700",
  },
  strategyTag: {
    fontSize: 11,
    fontWeight: "700",
  },
  summary: {
    fontSize: 13,
    lineHeight: 18,
  },
  declaredBlock: {
    marginTop: 4,
    gap: 6,
  },
  declaredLabel: {
    fontSize: 12,
    fontWeight: "600",
  },
  declaredInput: {
    minHeight: 46,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 12,
    fontSize: 14,
  },
});
