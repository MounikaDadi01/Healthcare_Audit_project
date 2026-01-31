import litellm
import asyncio
import random
import logging
from backend.config import settings

litellm.suppress_debug_info = True
litellm.set_verbose = False
litellm.drop_params = True  # Auto-drop unsupported params for different models

logger = logging.getLogger(__name__)


def _get_model_string() -> str:
    provider = settings.llm_provider
    model = settings.llm_model
    if provider == "gemini":
        return f"gemini/{model}"
    return model  # openai models use plain name


import time

async def complete(prompt: str, temperature: float = 0.1, max_retries: int = 5) -> str:
    """Send a prompt to the configured LLM with retry logic for rate limiting.

    Args:
        prompt: The prompt to send to the LLM
        temperature: Temperature parameter for generation
        max_retries: Maximum number of retries for rate limit errors (default: 5)

    Returns:
        The LLM response text

    Raises:
        Exception: If all retries are exhausted or non-retryable error occurs
    """
    model = _get_model_string()

    kwargs = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": 4096,
    }

    if settings.llm_provider == "openai":
        kwargs["api_key"] = settings.openai_api_key
    elif settings.llm_provider == "gemini":
        kwargs["api_key"] = settings.gemini_api_key

    for attempt in range(max_retries):
        try:
            start_time = time.time()
            response = await litellm.acompletion(**kwargs)
            elapsed = time.time() - start_time
            logger.info(f"LLM call completed in {elapsed:.2f}s")
            content = response.choices[0].message.content

            # Handle empty/None responses
            if not content:
                logger.warning(f"Empty response from LLM (attempt {attempt + 1}/{max_retries})")
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)
                    continue
                else:
                    raise ValueError("LLM returned empty response after all retries")

            return content
        except Exception as e:
            error_str = str(e).lower()

            # Check if it's a rate limit error (429 or similar)
            is_rate_limit = (
                "429" in error_str or
                "rate limit" in error_str or
                "quota" in error_str or
                "too many requests" in error_str
            )

            if is_rate_limit and attempt < max_retries - 1:
                # Exponential backoff with jitter
                base_delay = 2 ** attempt  # 1, 2, 4, 8, 16 seconds
                jitter = random.uniform(0, 1)  # Add 0-1 second jitter
                delay = base_delay + jitter

                logger.warning(f"Rate limit hit (attempt {attempt + 1}/{max_retries}), retrying in {delay:.2f}s...")
                await asyncio.sleep(delay)
                continue
            else:
                # Non-retryable error or exhausted retries
                raise


async def test_connection() -> dict:
    """Test the LLM connection with a simple prompt."""
    try:
        result = await complete("Reply with exactly: OK")
        return {"status": "connected", "response": result[:50]}
    except Exception as e:
        return {"status": "error", "error": str(e)}
