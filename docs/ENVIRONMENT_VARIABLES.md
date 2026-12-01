# APOLLON Environment Variables Reference

Copy [`.env.example`](file:///e:/ANTIGRAVITY/TESTING-NEW/.env.example) to `.env` for local development or paste variables into your hosting dashboard (`Render`, `Railway`, `Vercel`, `Netlify`, or `Expo EAS`). **Never commit `.env` or paste backend secrets into `EXPO_PUBLIC_*` variables.**

## 1. Backend Service (`services/brain`) — Server-Only Secrets & Runtime

| Variable | Required In Prod | Visibility | Default / Example | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `APP_ENV` | Recommended | Server-only | `production` (dev: `development`) | Controls environment label in `/api/v1/health/roundtrip`. |
| `APP_NAME` | No | Server-only | `APOLLON Brain` | Service title reported in OpenAPI/health output. |
| `BRAIN_HOST` | No | Server-only | `0.0.0.0` (prod), `127.0.0.1` (dev) | Bind host for Uvicorn. |
| `BRAIN_PORT` | No | Server-only | `8000` (Render sets `PORT`) | HTTP port; Dockerfile reads `${PORT:-8000}`. |
| `CORS_ORIGINS` | **Yes** | Server-only | `https://apollon.vercel.app` | Comma-separated origins allowed for browser & WebSocket requests. |
| `DATABASE_URL` | **Yes** | **Secret** | `postgresql+asyncpg://user:pass@host:5432/apollon` | Async SQLAlchemy + Alembic database URL (`aiosqlite` for local dev, `asyncpg` for Postgres). |
| `JWT_SECRET_KEY` | **Yes** | **Secret** | 32+ random characters (e.g. `openssl rand -hex 32`) | HS256 signing key for user login JWT tokens. Change from dev placeholder before deploy. |
| `JWT_ALGORITHM` | No | Server-only | `HS256` | Signing algorithm for JWT tokens. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | Server-only | `60` | Session JWT lifetime in minutes. |
| `RATE_LIMIT_ENABLED` | Recommended | Server-only | `true` | Enables sliding-window `429` rate limits across auth/upload/API routes. |
| `RATE_LIMIT_AUTH_PER_MIN` | No | Server-only | `60` | Per-IP requests/min cap on `/api/v1/auth/login` and `/register`. |
| `RATE_LIMIT_UPLOAD_PER_MIN` | No | Server-only | `60` | Per-IP requests/min cap on `/api/v1/assets/upload` and `/voice/transcribe`. |
| `RATE_LIMIT_API_PER_MIN` | No | Server-only | `300` | Per-IP requests/min cap on general `/api/v1/*` endpoints. |

## 2. AI Organ Providers (`services/brain`) — Server-Only Secrets

When an AI provider key is unset and `ALLOW_MOCK_PROVIDERS=true`, APOLLON runs clearly labelled deterministic mock adapters (`metadata.mocked_providers`). Set `ALLOW_MOCK_PROVIDERS=false` in strict live production.

| Variable | Provider | Visibility | Example | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `ALLOW_MOCK_PROVIDERS` | All AI organs | Server-only | `false` (prod), `true` (dev) | Enables mock responses when keys/Ollama are unavailable. |
| `OLLAMA_BASE_URL` | Ollama router/local | Server-only | `https://your-ollama-host` (empty if unused) | Open Ollama endpoint for fast query routing (`01_master_brain_router`). |
| `OLLAMA_MODEL` | Ollama | Server-only | `llama3.2:3b` | Model name sent to Ollama `/api/chat`. |
| `GPT_OSS_BASE_URL` | OpenAI-compatible GPU host | Server-only | `https://api.together.xyz/v1` | Primary reasoning model endpoint (`gpt-oss-20b` / vLLM / Fireworks). |
| `GPT_OSS_API_KEY` | Reasoning API | **Secret** | `sk-...` | Bearer key for `GPT_OSS_BASE_URL`. |
| `GPT_OSS_MODEL` | Reasoning model | Server-only | `openai/gpt-oss-20b` | Reasoning model identifier. |
| `PERPLEXITY_API_KEY` | Perplexity Sonar | **Secret** | `pplx-...` | Live research citations and grounded verification. |
| `PERPLEXITY_MODEL` | Perplexity Sonar | Server-only | `sonar-pro` | Perplexity model identifier. |
| `GEMINI_API_KEY` | Google Gemini | **Secret** | `AIza...` | Multimodal vision/audio STT (`/api/v1/voice/transcribe`) and complementary checks. |
| `GEMINI_MODEL` | Google Gemini | Server-only | `gemini-2.5-flash` | Gemini model identifier. |

## 3. Simulation Worker (`services/sim`) & Docker Postgres

| Variable | Service | Visibility | Default / Example | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `SIM_STORAGE_DIR` | `services/sim` | Server-only | `./var/sim_assets` | Output directory for rendered `.mp4` Manim assets. |
| `MANIM_QUALITY` | `services/sim` | Server-only | `medium_quality` | Manim preset (`low_quality`, `medium_quality`, `high_quality`). |
| `POSTGRES_USER` | `docker-compose` DB | Server-only | `apollon` | Initial PostgreSQL user for containerized DB. |
| `POSTGRES_PASSWORD` | `docker-compose` DB | **Secret** | Random strong password | Initial PostgreSQL password for containerized DB. |
| `POSTGRES_DB` | `docker-compose` DB | Server-only | `apollon` | Initial PostgreSQL database name. |

## 4. Mobile & Web Frontend (`apps/mobile`) — Public Only

| Variable | Service | Visibility | Example | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `EXPO_PUBLIC_API_URL` | `apps/mobile` (`eas.json` / Vercel / Netlify) | **Public in JS bundle** | `https://apollon-brain.onrender.com` | Base HTTPS URL of the deployed `services/brain` API (automatically mapped to `wss://.../ws/social` for chat). Never place API keys here. |
