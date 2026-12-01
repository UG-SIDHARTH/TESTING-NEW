import * as DocumentPicker from "expo-document-picker";
import * as ImagePicker from "expo-image-picker";
import { useState } from "react";
import { Modal, Platform, Pressable, StyleSheet, Text, View } from "react-native";

import { UploadableAsset } from "../../services/brainClient";
import { MonochromeTheme } from "../../theme/tokens";

interface AttachmentSheetModalProps {
  visible: boolean;
  theme: MonochromeTheme;
  onClose: () => void;
  onAssetPicked: (asset: UploadableAsset) => Promise<void>;
}

async function resolveWebFile(
  uri: string,
  name: string,
  mimeType: string,
  existingFile?: File
): Promise<File | undefined> {
  if (existingFile) {
    return existingFile;
  }
  if (Platform.OS !== "web") {
    return undefined;
  }
  const resp = await fetch(uri);
  const blob = await resp.blob();
  return new File([blob], name, { type: mimeType || blob.type || "application/octet-stream" });
}

export function AttachmentSheetModal({
  visible,
  theme,
  onClose,
  onAssetPicked,
}: AttachmentSheetModalProps) {
  const [notice, setNotice] = useState<string | null>(null);

  const handleCamera = async () => {
    setNotice(null);
    const perm = await ImagePicker.requestCameraPermissionsAsync();
    if (!perm.granted) {
      setNotice(
        "Camera permission was denied. You can still upload images from Gallery or Documents."
      );
      return;
    }
    const result = await ImagePicker.launchCameraAsync({
      mediaTypes: ["images"],
      quality: 0.85,
    });
    if (result.canceled || result.assets.length === 0) {
      return;
    }
    const picked = result.assets[0];
    const name = picked.fileName ?? `camera_${Date.now()}.jpg`;
    const mimeType = picked.mimeType ?? "image/jpeg";
    const webFile = await resolveWebFile(picked.uri, name, mimeType, picked.file);
    onClose();
    await onAssetPicked({ uri: picked.uri, name, mimeType, webFile });
  };

  const handleGallery = async () => {
    setNotice(null);
    const perm = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (!perm.granted) {
      setNotice("Gallery permission was denied. Try selecting a document or typing your question.");
      return;
    }
    const result = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ["images"],
      quality: 0.9,
    });
    if (result.canceled || result.assets.length === 0) {
      return;
    }
    const picked = result.assets[0];
    const name = picked.fileName ?? `image_${Date.now()}.jpg`;
    const mimeType = picked.mimeType ?? "image/jpeg";
    const webFile = await resolveWebFile(picked.uri, name, mimeType, picked.file);
    onClose();
    await onAssetPicked({ uri: picked.uri, name, mimeType, webFile });
  };

  const handleDocuments = async () => {
    setNotice(null);
    const result = await DocumentPicker.getDocumentAsync({
      type: [
        "application/pdf",
        "text/plain",
        "text/markdown",
        "text/csv",
        "application/json",
        "image/*",
      ],
      copyToCacheDirectory: true,
    });
    if (result.canceled || result.assets.length === 0) {
      return;
    }
    const picked = result.assets[0];
    const mimeType = picked.mimeType ?? "application/octet-stream";
    const webFile = await resolveWebFile(picked.uri, picked.name, mimeType, picked.file);
    onClose();
    await onAssetPicked({ uri: picked.uri, name: picked.name, mimeType, webFile });
  };

  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onClose}>
      <View style={styles.backdrop}>
        <Pressable style={styles.flex} onPress={onClose} />
        <View
          testID="attachment-sheet-modal"
          style={[
            styles.sheet,
            { backgroundColor: theme.background, borderColor: theme.border },
          ]}
        >
          <View style={styles.header}>
            <Text style={[styles.title, { color: theme.textPrimary }]}>
              Add Academic Material
            </Text>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel="Close Attachment Sheet"
              onPress={onClose}
              style={[styles.closeBtn, { borderColor: theme.border }]}
            >
              <Text style={[styles.closeText, { color: theme.textPrimary }]}>Cancel</Text>
            </Pressable>
          </View>

          {notice ? (
            <View style={[styles.noticeBox, { borderColor: theme.statusWarning }]}>
              <Text style={[styles.noticeText, { color: theme.statusWarning }]}>{notice}</Text>
            </View>
          ) : null}

          <Pressable
            testID="attach-camera-button"
            accessibilityRole="button"
            onPress={() => {
              void handleCamera();
            }}
            style={[
              styles.optionBtn,
              { backgroundColor: theme.surface, borderColor: theme.border },
            ]}
          >
            <Text style={[styles.optionTitle, { color: theme.textPrimary }]}>Camera</Text>
            <Text style={[styles.optionSub, { color: theme.textSecondary }]}>
              Photograph handwritten equations, problem sheets, or whiteboard notes
            </Text>
          </Pressable>

          <Pressable
            testID="attach-gallery-button"
            accessibilityRole="button"
            onPress={() => {
              void handleGallery();
            }}
            style={[
              styles.optionBtn,
              { backgroundColor: theme.surface, borderColor: theme.border },
            ]}
          >
            <Text style={[styles.optionTitle, { color: theme.textPrimary }]}>Photo Gallery</Text>
            <Text style={[styles.optionSub, { color: theme.textSecondary }]}>
              Select saved diagrams or screenshots from your device
            </Text>
          </Pressable>

          <Pressable
            testID="attach-document-button"
            accessibilityRole="button"
            onPress={() => {
              void handleDocuments();
            }}
            style={[
              styles.optionBtn,
              { backgroundColor: theme.surface, borderColor: theme.border },
            ]}
          >
            <Text style={[styles.optionTitle, { color: theme.textPrimary }]}>
              Documents & Files
            </Text>
            <Text style={[styles.optionSub, { color: theme.textSecondary }]}>
              Upload PDF papers, lab notes (.txt, .md), CSV data, or JSON (max 15 MB)
            </Text>
          </Pressable>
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
    padding: 16,
    paddingBottom: 24,
    gap: 10,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 4,
  },
  title: {
    fontSize: 17,
    fontWeight: "700",
  },
  closeBtn: {
    minHeight: 44,
    paddingHorizontal: 12,
    borderWidth: 1,
    borderRadius: 8,
    justifyContent: "center",
  },
  closeText: {
    fontSize: 13,
    fontWeight: "600",
  },
  noticeBox: {
    borderWidth: 1,
    borderRadius: 8,
    padding: 10,
  },
  noticeText: {
    fontSize: 12,
    fontWeight: "600",
  },
  optionBtn: {
    minHeight: 60,
    borderWidth: 1,
    borderRadius: 12,
    padding: 12,
    gap: 4,
  },
  optionTitle: {
    fontSize: 15,
    fontWeight: "700",
  },
  optionSub: {
    fontSize: 12,
    lineHeight: 16,
  },
});
