"""AI and computational organ adapters."""

from .base import BaseOrganAdapter, OrganExecutionError, OrganResult, run_with_timeout_and_retries
from .cpp_bridge import CppComputeAdapter
from .gemini import GeminiAdapter
from .gpt_oss import GptOssAdapter
from .ollama import OllamaAdapter
from .perplexity import PerplexityAdapter
from .scipy_verifier import (
    SciPyVerifierAdapter,
    reconcile_llm_and_scipy,
    verify_escape_velocity,
    verify_gaussian_integral,
    verify_hohmann_transfer,
    verify_projectile_motion,
)

__all__ = [
    "BaseOrganAdapter",
    "CppComputeAdapter",
    "GeminiAdapter",
    "GptOssAdapter",
    "OllamaAdapter",
    "OrganExecutionError",
    "OrganResult",
    "PerplexityAdapter",
    "SciPyVerifierAdapter",
    "reconcile_llm_and_scipy",
    "run_with_timeout_and_retries",
    "verify_escape_velocity",
    "verify_gaussian_integral",
    "verify_hohmann_transfer",
    "verify_projectile_motion",
]
