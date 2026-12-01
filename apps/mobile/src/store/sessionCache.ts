import type { LearningMode, MessageRecord } from "@apollon/schemas";
import { useSyncExternalStore } from "react";

export interface CachedSessionSnapshot {
  activeConvId: string | null;
  mode: LearningMode;
  visualsEnabled: boolean;
  declaredLevel: string;
  messages: MessageRecord[];
  draftText: string;
  updatedAt: string;
}

const SESSION_KEY = "apollon_active_session_v1";

const DEFAULT_SNAPSHOT: CachedSessionSnapshot = {
  activeConvId: null,
  mode: "masterclass",
  visualsEnabled: true,
  declaredLevel: "",
  messages: [],
  draftText: "",
  updatedAt: "",
};

let memorySnapshot: CachedSessionSnapshot = { ...DEFAULT_SNAPSHOT };
let cachedNetworkOffline =
  typeof navigator !== "undefined" && typeof navigator.onLine === "boolean"
    ? !navigator.onLine
    : false;

const listeners = new Set<() => void>();
let browserEventsBound = false;

function notify(): void {
  for (const listener of listeners) {
    listener();
  }
}

function ensureBrowserNetworkListeners(): void {
  if (browserEventsBound || typeof window === "undefined" || !window.addEventListener) {
    return;
  }
  browserEventsBound = true;
  window.addEventListener("online", () => {
    setNetworkOffline(false);
  });
  window.addEventListener("offline", () => {
    setNetworkOffline(true);
  });
}

export function setNetworkOffline(offline: boolean): void {
  if (cachedNetworkOffline !== offline) {
    cachedNetworkOffline = offline;
    notify();
  }
}

export function getNetworkOffline(): boolean {
  ensureBrowserNetworkListeners();
  return cachedNetworkOffline;
}

export function useNetworkStatus(): { isOffline: boolean } {
  ensureBrowserNetworkListeners();
  const isOffline = useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => cachedNetworkOffline,
    () => false
  );
  return { isOffline };
}

export function readCachedSessionSnapshot(): CachedSessionSnapshot {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      const raw = window.localStorage.getItem(SESSION_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as Partial<CachedSessionSnapshot>;
        memorySnapshot = {
          activeConvId: typeof parsed.activeConvId === "string" ? parsed.activeConvId : null,
          mode:
            parsed.mode === "masterclass" ||
            parsed.mode === "quick" ||
            parsed.mode === "theory" ||
            parsed.mode === "direct"
              ? parsed.mode
              : "masterclass",
          visualsEnabled:
            typeof parsed.visualsEnabled === "boolean" ? parsed.visualsEnabled : true,
          declaredLevel: typeof parsed.declaredLevel === "string" ? parsed.declaredLevel : "",
          messages: Array.isArray(parsed.messages) ? parsed.messages.slice(-50) : [],
          draftText: typeof parsed.draftText === "string" ? parsed.draftText : "",
          updatedAt: typeof parsed.updatedAt === "string" ? parsed.updatedAt : "",
        };
      }
    }
  } catch {
    // Fallback to in-memory snapshot if storage is unavailable.
  }
  return memorySnapshot;
}

export function writeCachedSessionSnapshot(
  snapshot: Omit<CachedSessionSnapshot, "updatedAt">
): void {
  const next: CachedSessionSnapshot = {
    ...snapshot,
    messages: snapshot.messages.slice(-50),
    updatedAt: new Date().toISOString(),
  };
  memorySnapshot = next;
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      window.localStorage.setItem(SESSION_KEY, JSON.stringify(next));
    }
  } catch {
    // Ignore storage quota or SSR errors.
  }
}

export function clearCachedSessionSnapshot(): void {
  memorySnapshot = { ...DEFAULT_SNAPSHOT };
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      window.localStorage.removeItem(SESSION_KEY);
    }
  } catch {
    // Ignore storage errors.
  }
}

export function isNetworkOrOutageError(err: unknown): boolean {
  if (!(err instanceof Error)) {
    return false;
  }
  const msg = err.message.toLowerCase();
  return (
    err.name === "TypeError" ||
    msg.includes("network") ||
    msg.includes("failed to fetch") ||
    msg.includes("load failed") ||
    msg.includes("timed out") ||
    msg.includes("http 502") ||
    msg.includes("http 503") ||
    msg.includes("http 504")
  );
}
