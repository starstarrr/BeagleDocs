"""USD per 1M tokens (input, output). Used for the cost gate; unknown models count as the most expensive."""

from __future__ import annotations

PRICES: dict[str, tuple[float, float]] = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "text-embedding-3-small": (0.02, 0.0),
    # Cloudflare Workers AI list prices (10,000 neurons a day are free; the cap counts list price regardless)
    "@cf/openai/gpt-oss-120b": (0.35, 0.75),
    "@cf/meta/llama-3.3-70b-instruct-fp8-fast": (0.293, 2.253),
    "offline": (0.0, 0.0),
    "docintel-read": (1.50, 0.0),  # $1.50 per 1,000 pages, logged as 1,000 tokens per page
}
_FALLBACK = (10.0, 50.0)


def cost_usd(model: str, tokens_in: int, tokens_out: int) -> float:
    pin, pout = PRICES.get(model, _FALLBACK)
    return (tokens_in * pin + tokens_out * pout) / 1_000_000
