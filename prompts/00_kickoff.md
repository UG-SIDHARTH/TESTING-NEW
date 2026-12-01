# Kickoff prompt (paste into Agent Manager, Planning mode)

You are the principal engineer and product implementation lead for APOLLON. The permanent rules are in .agent/rules/apollon.md and the full product vision is in docs/APOLLON_SPEC.md. Read both completely before doing anything else.

GOAL
Deliver the complete, integrated APOLLON application, in phases, with every claimed feature verified by running it. The deliverable is a runnable monorepo, not a document.

STEP 0 - INSPECT (no installs yet)
Inspect the workspace and my machine: OS, Node, npm or pnpm, Python version, Git, Android Studio or emulator availability, Xcode availability (macOS only), ffmpeg, a LaTeX distribution (needed by Manim), a C++ compiler, and whether Ollama is installed. Report what exists and what is missing in a short artifact. Ask permission before installing anything global.

STEP 1 - PLAN
Produce an Implementation Plan artifact containing:
- Proposed monorepo layout: /apps/mobile (Expo), /services/brain (FastAPI), /services/sim (Manim and C++ workers), /packages/schemas (shared JSON schemas and TypeScript types), /docs.
- The dual-channel response schema, the cognitive-profile schema, and the orchestration task schema.
- Database schema for users, conversations, messages, profiles, diagnostics, assets, follows, chats, groups (with a backend-enforced 200-member limit) and shared sessions.
- How the four user modes map to backend strategies: Masterclass -> STUDY, Quick -> INSTANT, Theory -> ASK with non-visual routing, Direct -> STUDY without diagnostics.
- Orchestration design: routing, concurrent execution with asyncio.gather and concurrency limits, dependency graph, timeouts, retries, validation, disagreement reconciliation.
- Realistic hosting plan: frontend on Vercel or Netlify, backend on a persistent host such as Render, Railway or Fly.io, managed Postgres. Be explicit that static hosts cannot run the Python backend.
- Known risks and the fallback for each (for example: GPT-OSS needs GPU-class hosting, so default to a hosted OpenAI-compatible endpoint or Gemini through the adapter; Manim needs ffmpeg and LaTeX on the worker; Three.js on mobile needs a deliberate rendering strategy).
- A phase list with a concrete verification checklist per phase.
Stop and wait for my approval of the plan before writing code.

STEP 2 - BUILD PHASE 1 ONLY after approval
Scaffold the monorepo, get the Expo app and FastAPI backend running together locally, wire a health-check round trip, and set up the database with migrations. Run both, capture proof, and deliver a Walkthrough artifact.

THEN WAIT. I will give you each following phase as a separate task.

SCOPE REMINDERS
- 80% learning experience, 20% academic social. No extra social-media features.
- Masterclass diagnostic uses short open-ended questions (about 5 to 6, adaptive), never mandatory multiple choice.
- Every adjustable simulation variable must map to a real equation. Label each simulation as physically validated, mathematically derived, or conceptual.
- I will provide UI reference screenshots later. When I do, inspect each one and translate it into component structure, spacing and behaviour.
