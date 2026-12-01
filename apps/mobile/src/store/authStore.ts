import { AuthUserSummary } from "@apollon/schemas";
import { useEffect, useState } from "react";
import { Platform } from "react-native";

const STORAGE_KEY = "apollon_auth_session_v1";

interface AuthState {
  token: string | null;
  user: AuthUserSummary | null;
}

function loadInitial(): AuthState {
  if (Platform.OS === "web" && typeof window !== "undefined" && window.localStorage) {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as AuthState;
        if (parsed && typeof parsed.token === "string" && parsed.user) {
          return parsed;
        }
      }
    } catch {
      // Ignore storage read errors.
    }
  }
  return { token: null, user: null };
}

let state: AuthState = loadInitial();
const listeners = new Set<() => void>();

function persist(next: AuthState) {
  if (Platform.OS === "web" && typeof window !== "undefined" && window.localStorage) {
    try {
      if (next.token && next.user) {
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      } else {
        window.localStorage.removeItem(STORAGE_KEY);
      }
    } catch {
      // Ignore storage write errors.
    }
  }
}

export const authStore = {
  getState(): AuthState {
    return { ...state };
  },
  setSession(token: string, user: AuthUserSummary) {
    state = { token, user };
    persist(state);
    listeners.forEach((fn) => fn());
  },
  clearSession() {
    state = { token: null, user: null };
    persist(state);
    listeners.forEach((fn) => fn());
  },
};

export function useAuthStore(): AuthState {
  const [snap, setSnap] = useState<AuthState>(() => authStore.getState());
  useEffect(() => {
    const fn = () => setSnap(authStore.getState());
    listeners.add(fn);
    return () => {
      listeners.delete(fn);
    };
  }, []);
  return snap;
}
