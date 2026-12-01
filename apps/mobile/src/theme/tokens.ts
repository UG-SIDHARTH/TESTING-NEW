import { ColorSchemeName } from "react-native";

export interface MonochromeTheme {
  scheme: "light" | "dark";
  background: string;
  surface: string;
  surfaceElevated: string;
  border: string;
  textPrimary: string;
  textSecondary: string;
  textMuted: string;
  buttonFill: string;
  buttonText: string;
  inputBackground: string;
  statusSuccess: string;
  statusWarning: string;
  statusError: string;
}

const LIGHT_THEME: MonochromeTheme = {
  scheme: "light",
  background: "#FFFFFF",
  surface: "#F6F6F6",
  surfaceElevated: "#EFEFEF",
  border: "#DCDCDC",
  textPrimary: "#0A0A0A",
  textSecondary: "#404040",
  textMuted: "#737373",
  buttonFill: "#0A0A0A",
  buttonText: "#FFFFFF",
  inputBackground: "#FFFFFF",
  statusSuccess: "#15803D",
  statusWarning: "#B45309",
  statusError: "#B91C1C",
};

const DARK_THEME: MonochromeTheme = {
  scheme: "dark",
  background: "#000000",
  surface: "#111111",
  surfaceElevated: "#1B1B1B",
  border: "#2A2A2A",
  textPrimary: "#FAFAFA",
  textSecondary: "#D4D4D4",
  textMuted: "#8C8C8C",
  buttonFill: "#FAFAFA",
  buttonText: "#000000",
  inputBackground: "#0A0A0A",
  statusSuccess: "#22C55E",
  statusWarning: "#F59E0B",
  statusError: "#EF4444",
};

export function getMonochromeTheme(
  scheme: ColorSchemeName | null | undefined
): MonochromeTheme {
  return scheme === "dark" ? DARK_THEME : LIGHT_THEME;
}
