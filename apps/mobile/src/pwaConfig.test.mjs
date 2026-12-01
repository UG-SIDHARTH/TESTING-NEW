import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const MOBILE_ROOT = path.resolve(import.meta.dirname, "..");

test("app.json configures Android package, iOS bundleIdentifier, splash plugin, and monochrome branding", () => {
  const appJson = JSON.parse(fs.readFileSync(path.join(MOBILE_ROOT, "app.json"), "utf-8"));
  assert.equal(appJson.expo.name, "APOLLON");
  assert.equal(appJson.expo.userInterfaceStyle, "automatic");
  const splashPlugin = appJson.expo.plugins.find(
    (p) => Array.isArray(p) && p[0] === "expo-splash-screen"
  );
  assert.ok(splashPlugin);
  assert.equal(splashPlugin[1].backgroundColor, "#000000");
  assert.equal(appJson.expo.ios.bundleIdentifier, "com.apollon.learning");
  assert.equal(appJson.expo.android.package, "com.apollon.learning");
  assert.equal(appJson.expo.web.display, "standalone");
  assert.equal(appJson.expo.web.themeColor, "#000000");
});

test("eas.json defines development, preview, and production profiles without leaked secrets", () => {
  const raw = fs.readFileSync(path.join(MOBILE_ROOT, "eas.json"), "utf-8");
  const eas = JSON.parse(raw);
  assert.ok(eas.build.development);
  assert.ok(eas.build.preview);
  assert.ok(eas.build.production);
  assert.equal(eas.build.preview.android.buildType, "apk");
  assert.equal(eas.build.production.android.buildType, "app-bundle");
  assert.equal(/JWT_SECRET|GEMINI_API_KEY|PERPLEXITY_API_KEY|GPT_OSS_API_KEY/i.test(raw), false);
});

test("PWA manifest.json and sw.js are valid and never fabricate offline AI responses", () => {
  const manifest = JSON.parse(
    fs.readFileSync(path.join(MOBILE_ROOT, "public", "manifest.json"), "utf-8")
  );
  assert.equal(manifest.display, "standalone");
  assert.equal(manifest.background_color, "#000000");
  assert.equal(manifest.theme_color, "#000000");
  assert.equal(manifest.icons.length >= 2, true);
  for (const icon of manifest.icons) {
    const fileName = icon.src.replace(/^\//, "");
    assert.equal(fs.existsSync(path.join(MOBILE_ROOT, "public", fileName)), true);
  }

  const sw = fs.readFileSync(path.join(MOBILE_ROOT, "public", "sw.js"), "utf-8");
  assert.match(sw, /\/api\//);
  assert.match(sw, /503/);
  assert.match(sw, /Offline/);
});
