# Phase 3 - The Brain and organ adapters

Run as its own agent task after the previous phase's Walkthrough is verified.

Implement the Python Brain: router, adapters for Ollama, GPT-OSS (via a configurable endpoint), Perplexity and Gemini, SciPy verification service, and the optional C++ module behind a tested binding. Write all seven system prompts from spec section 4.5 as versioned files with strict JSON output schemas and validators. Provide a mock provider for each external service so the pipeline runs without keys. Write automated tests for routing, concurrent execution, timeouts, retries, and conflict reconciliation between an LLM answer and a SciPy result. Report which providers were tested live and which only with mocks.
