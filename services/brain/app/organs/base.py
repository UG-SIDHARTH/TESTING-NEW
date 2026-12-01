"""Base organ adapter interface, timeout/retry execution, and result contracts."""

from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Literal


class OrganExecutionError(RuntimeError):
    """Raised when an organ fails after retries or times out."""


@dataclass(frozen=True)
class OrganResult:
    """Standardized output produced by every AI or computational organ."""

    organ: str
    status: Literal["succeeded", "failed", "timed_out", "skipped"]
    is_mock: bool
    provider_label: str
    payload: dict[str, Any] = field(default_factory=dict)
    raw_text: str = ""
    duration_ms: int = 0
    attempts: int = 1
    error: str | None = None


class BaseOrganAdapter(ABC):
    """Abstract interface implemented by all swappable AI/compute organs."""

    organ_name: str

    @abstractmethod
    def is_live_configured(self) -> bool:
        """Return True if live credentials/runtime are configured."""

    @abstractmethod
    async def execute(self, payload: dict[str, Any]) -> OrganResult:
        """Execute one organ call and return an OrganResult."""


async def run_with_timeout_and_retries(
    *,
    organ_name: str,
    coro_factory: Callable[[], Awaitable[OrganResult]],
    timeout_ms: int,
    max_retries: int,
    semaphore: asyncio.Semaphore | None = None,
    backoff_base_sec: float = 0.05,
) -> OrganResult:
    """Execute an async organ call under bounded concurrency, timeout, and exponential backoff."""
    start = time.perf_counter()
    last_error: str | None = None
    timed_out = False
    attempts = 0

    for attempt in range(max_retries + 1):
        attempts = attempt + 1
        try:

            async def _invoke() -> OrganResult:
                if semaphore is None:
                    return await coro_factory()
                async with semaphore:
                    return await coro_factory()

            result = await asyncio.wait_for(_invoke(), timeout=timeout_ms / 1000.0)
            elapsed = max(1, int((time.perf_counter() - start) * 1000))
            return OrganResult(
                organ=result.organ,
                status=result.status,
                is_mock=result.is_mock,
                provider_label=result.provider_label,
                payload=result.payload,
                raw_text=result.raw_text,
                duration_ms=elapsed,
                attempts=attempts,
                error=result.error,
            )
        except TimeoutError:
            timed_out = True
            last_error = f"{organ_name} timed out after {timeout_ms}ms (attempt {attempts})"
        except Exception as exc:
            timed_out = False
            last_error = f"{organ_name} error on attempt {attempts}: {exc}"

        if attempt < max_retries:
            await asyncio.sleep(backoff_base_sec * (2**attempt))

    elapsed = max(1, int((time.perf_counter() - start) * 1000))
    return OrganResult(
        organ=organ_name,
        status="timed_out" if timed_out else "failed",
        is_mock=False,
        provider_label=f"error:{organ_name}",
        payload={},
        raw_text="",
        duration_ms=elapsed,
        attempts=attempts,
        error=last_error,
    )
