"""Versioned system prompt loader and strict JSON schema validator."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from .schemas import PROMPT_OUTPUT_MODELS

TModel = TypeVar("TModel", bound=BaseModel)

_PROMPTS_DIR = Path(__file__).resolve().parent / "v1"
_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)
_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```$", re.DOTALL | re.IGNORECASE)


class PromptValidationError(ValueError):
    """Raised when a prompt template or LLM JSON output fails strict validation."""


@dataclass(frozen=True)
class VersionedPrompt:
    prompt_id: str
    version: str
    spec_section: str
    output_schema_name: str
    body: str


def _parse_frontmatter(raw_text: str, path: Path) -> VersionedPrompt:
    match = _FRONTMATTER_RE.match(raw_text)
    if not match:
        raise PromptValidationError(f"Prompt file missing YAML frontmatter: {path.name}")
    header_text, body = match.groups()
    meta: dict[str, str] = {}
    for line in header_text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()

    for required_key in ("prompt_id", "version", "spec_section", "output_schema"):
        if not meta.get(required_key):
            raise PromptValidationError(f"Missing '{required_key}' in prompt {path.name}")

    return VersionedPrompt(
        prompt_id=meta["prompt_id"],
        version=meta["version"],
        spec_section=meta["spec_section"],
        output_schema_name=meta["output_schema"],
        body=body.strip(),
    )


def load_all_prompts() -> dict[str, VersionedPrompt]:
    """Load and validate all versioned system prompts from v1/."""
    prompts: dict[str, VersionedPrompt] = {}
    for file_path in sorted(_PROMPTS_DIR.glob("*.md")):
        parsed = _parse_frontmatter(file_path.read_text(encoding="utf-8"), file_path)
        if parsed.prompt_id not in PROMPT_OUTPUT_MODELS:
            raise PromptValidationError(
                f"Unknown prompt_id '{parsed.prompt_id}' in {file_path.name}"
            )
        prompts[parsed.prompt_id] = parsed
    missing = set(PROMPT_OUTPUT_MODELS.keys()) - set(prompts.keys())
    if missing:
        raise PromptValidationError(f"Missing required system prompt files: {sorted(missing)}")
    return prompts


def get_prompt(prompt_id: str) -> VersionedPrompt:
    prompts = load_all_prompts()
    if prompt_id not in prompts:
        raise PromptValidationError(f"Prompt '{prompt_id}' not found")
    return prompts[prompt_id]


def validate_prompt_json(prompt_id: str, raw_output: str | dict) -> BaseModel:
    """Parse and strictly validate LLM output against the prompt's Pydantic schema."""
    model_cls = PROMPT_OUTPUT_MODELS.get(prompt_id)
    if model_cls is None:
        raise PromptValidationError(f"No schema registered for prompt_id '{prompt_id}'")

    if isinstance(raw_output, dict):
        data = raw_output
    else:
        cleaned = raw_output.strip()
        fence_match = _CODE_FENCE_RE.match(cleaned)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise PromptValidationError(
                f"Prompt '{prompt_id}' emitted invalid JSON: {exc}"
            ) from exc

    try:
        return model_cls.model_validate(data)
    except ValidationError as exc:
        raise PromptValidationError(
            f"Prompt '{prompt_id}' output failed schema validation: {exc}"
        ) from exc
