# APOLLON - Permanent Engineering Rules

Product: APOLLON, an AI tutor and academic social app for engineering and science students. Full vision is in docs/APOLLON_SPEC.md. Read it before planning any task.

## Mission
Build the real, runnable application, not snippets, mockups or isolated demos. When a technology fails, replace the technology, never the feature. Document every substitution in docs/DECISIONS.md.

## Stack (replaceable only per the fallback rule)
- Frontend: React Native + Expo + TypeScript + Expo Router, Reanimated, Gesture Handler, React Native Web.
- Backend: Python + FastAPI + asyncio, a persistent database (PostgreSQL in production, SQLite for local dev).
- Engines: Ollama and GPT-OSS (server-side only), Perplexity API, Gemini adapter, SciPy, optional C++ via a validated binding, Manim, Three.js.
- All AI engines sit behind adapter interfaces so any model can be swapped.

## Non-negotiable behaviours
1. Inspect the existing workspace before installing or changing anything. Never destroy working code.
2. Never fabricate: no fake API responses, fake test passes, fake installs or fake deployments. If a key or account is missing, build the adapter, add a clearly labelled mock provider for local dev, and list the exact credential needed.
3. Never put private keys in the app bundle, source, HTML or git. Use .env files (gitignored) and a committed .env.example.
4. Never purchase, subscribe, create accounts or publish to stores without asking me first.
5. Math and physics answers must be computed by SciPy or validated C++ and checked for units. An LLM alone is never the source of a numerical result.
6. Every AI response uses the typed dual-channel schema (voice_script + visual_workspace) and is validated before display. Reject and retry invalid output.
7. Black-and-white monochrome UI that follows OS light/dark mode. Colour only for functional status or scientific data.
8. Mobile first: safe areas, keyboard-aware layouts, no horizontal overflow, touch targets of at least 44pt.
9. Three.js runs in a dedicated full-screen simulation surface (for example a WebGL view via expo-gl with three, or a single purpose-built WebView screen). The rest of the app stays native. Simulation state must survive entering and leaving the screen.
10. A failed visualization, provider or network call must never destroy an otherwise successful lecture. Always degrade gracefully.

## Working style
- Produce a Task List and Implementation Plan artifact before coding, and update the Task List as you go.
- Work phase by phase. Do not start the next phase until the current phase's verification passes.
- Commit after each working milestone with a clear message.
- Run the app, tests and linters yourself in the terminal. Use the browser agent to exercise the web build and capture screenshots or recordings as proof.
- End every task with a Walkthrough artifact that states what works (with evidence), what is mocked, what is untested, and what I must do manually.
- If blocked on one component, continue with independent components and report the blocker.
