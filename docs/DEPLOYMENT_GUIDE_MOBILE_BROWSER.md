# APOLLON Deployment Guide (100% Doable From a Phone Browser)

This guide explains how to deploy APOLLON live on HTTPS using only web dashboards on a mobile phone browser, while keeping the genuine React Native native app (`apps/mobile`) separate from web hosting and never deploying a Python WebSocket backend onto static-only hosts.

---

## Architecture Overview

- **Static Web & PWA (`apps/mobile`)** -> Host on **Vercel** or **Netlify** (free HTTPS CDN hosting for static files + SPA routing, installing on iOS/Android home screens via `/manifest.json` + `/sw.js`).
- **Python FastAPI + WebSocket Backend (`services/brain`) + PostgreSQL** -> Host on **Render**, **Railway**, or **Fly.io** (persistent Docker container hosting via `services/brain/Dockerfile` + managed PostgreSQL).
- **Native Android & iOS Builds (`apps/mobile`)** -> Cloud-built by **Expo Application Services (EAS)** using [`eas.json`](file:///e:/ANTIGRAVITY/TESTING-NEW/apps/mobile/eas.json), then submitted to **Google Play Console** (`.aab`) and **Apple App Store Connect** (`.ipa`).

> Note per APOLLON Spec §11.5: Installing the web version as a PWA or wrapping it via `PWABuilder` / `Median.co` does **not** replace the primary React Native native architecture in [`apps/mobile`](file:///e:/ANTIGRAVITY/TESTING-NEW/apps/mobile/app.json). Use EAS for genuine Play Store / App Store releases and PWA/Vercel/Netlify for instant browser access.

---

## Step 1 — Push Repository to GitHub (From Phone Browser or Local Machine)

1. Open `https://github.com/new` in your phone browser, create a private or public repository (e.g. `apollon`), and ensure this workspace's `main` branch is pushed to `origin main`.
2. Confirm no `.env`, `.db`, `var/`, or API keys exist in the GitHub repository (protected by [`.gitignore`](file:///e:/ANTIGRAVITY/TESTING-NEW/.gitignore)).

---

## Step 2 — Deploy PostgreSQL + Backend (`services/brain`) on Render (Phone Browser)

1. Open `https://dashboard.render.com` on your phone browser and sign in with GitHub.
2. **Create Managed PostgreSQL:**
   - Tap **New + -> PostgreSQL**.
   - Name: `apollon-db`, select Free or Starter plan -> **Create Database**.
   - Copy the **Internal Database URL** (`postgres://user:pass@host/db`) and replace the prefix `postgres://` with `postgresql+asyncpg://`.
3. **Create Backend Web Service:**
   - Tap **New + -> Web Service** -> select your GitHub `apollon` repo.
   - **Environment / Language:** Select **Docker**.
   - **Root Directory:** leave blank (monorepo root `.`).
   - **Dockerfile Path:** `services/brain/Dockerfile`.
   - **Health Check Path:** `/api/v1/health/roundtrip`.
4. **Add Environment Variables** in Render's **Environment** tab:
   - `APP_ENV` = `production`
   - `DATABASE_URL` = `postgresql+asyncpg://...` (from step 2)
   - `JWT_SECRET_KEY` = paste a strong 32+ character random string
   - `CORS_ORIGINS` = temporary `*` or your Vercel/Netlify URL once created in Step 3 (update to exact HTTPS URL afterwards!)
   - `ALLOW_MOCK_PROVIDERS` = `false` (or `true` temporarily if you haven't added AI provider keys yet)
   - Optional live AI keys: `GEMINI_API_KEY`, `PERPLEXITY_API_KEY`, `GPT_OSS_BASE_URL`, `GPT_OSS_API_KEY`
5. Tap **Create Web Service**. Once deployed, copy your backend HTTPS URL (e.g. `https://apollon-brain.onrender.com`).
6. Open `https://apollon-brain.onrender.com/api/v1/health/roundtrip` in your phone browser and confirm `"api_reachable": true` and `"tables_count": 14`.

*(Optional Railway alternative: Create Project -> Add PostgreSQL + Add GitHub Repo service, configure **Dockerfile Path** = `services/brain/Dockerfile` in Settings, paste the same env vars using `postgresql+asyncpg://...`, and generate a public HTTPS domain.)*

---

## Step 3 — Deploy Web & PWA (`apps/mobile`) on Vercel or Netlify (Phone Browser)

### Option A: Vercel (Recommended for SPA + PWA)
1. Open `https://vercel.com/new` in your phone browser and import your GitHub `apollon` repo.
2. Set **Root Directory** to `apps/mobile` (Vercel automatically reads [`apps/mobile/vercel.json`](file:///e:/ANTIGRAVITY/TESTING-NEW/apps/mobile/vercel.json)).
3. Under **Build & Development Settings** (override if needed):
   - **Build Command:** `npm run build:web`
   - **Output Directory:** `dist`
   - **Install Command:** `cd ../.. && npm ci`
4. Add **Environment Variable**:
   - `EXPO_PUBLIC_API_URL` = `https://apollon-brain.onrender.com` (your Step 2 backend URL, **no trailing slash**).
5. Tap **Deploy**.
6. Copy your live HTTPS Vercel URL (e.g. `https://apollon-web.vercel.app`) and paste it into `CORS_ORIGINS` on Render (Step 2) so browser login, uploads, and WebSockets succeed.

### Option B: Netlify
1. Open `https://app.netlify.com` -> **Add new site -> Import from Git**.
2. Set **Base directory** to `apps/mobile`, **Build command** `npm run build:web`, **Publish directory** `dist` ([`apps/mobile/netlify.toml`](file:///e:/ANTIGRAVITY/TESTING-NEW/apps/mobile/netlify.toml) sets SPA redirects & service-worker headers).
3. Add `EXPO_PUBLIC_API_URL` in Site Settings -> Environment Variables, trigger deploy, and update `CORS_ORIGINS` on Render.

### Install as Mobile PWA
- Open your Vercel/Netlify HTTPS URL on Chrome (Android) -> menu -> **Install app / Add to Home screen**, or Safari (iOS) -> Share -> **Add to Home Screen**.

---

## Step 4 — Build Native Android & iOS Apps via Expo EAS Cloud Dashboard

All native build profiles (`development`, `preview`, `production`) are ready in [`apps/mobile/eas.json`](file:///e:/ANTIGRAVITY/TESTING-NEW/apps/mobile/eas.json).

1. Update `"EXPO_PUBLIC_API_URL"` inside `apps/mobile/eas.json` (`preview` and `production` sections) to your real HTTPS backend URL from Step 2.
2. Sign in at `https://expo.dev`, create project `@<your-org>/apollon`, or link via GitHub in **Expo Dashboard -> Projects -> Builds**:
   - **Android APK preview** (sideload onto Android phone): run profile `preview`.
   - **Android Play Store `.aab`**: run profile `production`.
   - **iOS `.ipa`**: run profile `production` (requires Apple Developer signing credentials inside Expo dashboard).
3. *(Alternative PWA wrapper pathway — Spec §11.5)*: You may optionally point `https://www.pwabuilder.com` at your live Step 3 PWA URL to package an Android TWA wrapper for testing, while keeping EAS native builds as your primary release artifact.

---

## Exact Remaining Manual Steps & Required Credentials

Nothing has been created, signed, or published automatically. To finish public release yourself, you will need:

1. **GitHub account & remote push** (`git push -u origin main`) if not yet synced to your GitHub account.
2. **Render or Railway account** + credit/plan selection to run persistent Python Docker + PostgreSQL hosting (`services/brain`).
3. **Production secrets** pasted strictly in the backend dashboard:
   - `JWT_SECRET_KEY` (32+ random characters)
   - `DATABASE_URL` (`postgresql+asyncpg://...`)
   - AI provider keys (optional if using `ALLOW_MOCK_PROVIDERS=true` for staging, required for live AI): `GEMINI_API_KEY`, `PERPLEXITY_API_KEY`, `GPT_OSS_BASE_URL` + `GPT_OSS_API_KEY`, or remote `OLLAMA_BASE_URL`.
4. **Vercel or Netlify account** linked to GitHub (`apps/mobile`) with public `EXPO_PUBLIC_API_URL` set to your backend HTTPS domain.
5. **Expo (`expo.dev`) account** + linking EAS project ID in [`apps/mobile/app.json`](file:///e:/ANTIGRAVITY/TESTING-NEW/apps/mobile/app.json) (`extra.eas.projectId`).
6. **Google Play Console account** (\$25 one-time fee) + Android Upload Keystore (managed by EAS) to publish the `production` `.aab`.
7. **Apple Developer Program membership** (\$99/year) + App Store Connect app record (`com.apollon.learning`) + Apple Distribution Certificate & Provisioning Profile (managed by EAS) to build & publish the iOS `.ipa`.
8. **Verification on live URLs:** Confirm `https://<backend>/api/v1/health/roundtrip`, HTTPS WebSocket connection (`wss://<backend>/ws/social`), and PWA offline banner behavior after deployment.
