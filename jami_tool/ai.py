"""One place that builds the Claude client, so the key and workspace rules live once."""
import os
from pathlib import Path

from .config import ROOT

# $ per million tokens (input, output), for the cost line in report.json
PRICES = {"claude-sonnet-5": (2.0, 10.0), "claude-opus-5-5": (4.0, 20.0), "claude-haiku-4-5": (1.0, 5.0)}


def has_key():
    from dotenv import load_dotenv

    load_dotenv(Path(ROOT) / ".env")
    return os.getenv("ANTHROPIC_API_KEY", "") not in ("", "your_key_here")


def client(timeout=60.0, max_retries=1):
    """None when there's no key. Keys not tied to one workspace need it named on every request."""
    if not has_key():
        return None
    from anthropic import Anthropic

    workspace = os.getenv("ANTHROPIC_WORKSPACE_ID", "").strip()
    return Anthropic(timeout=timeout, max_retries=max_retries,
                     default_headers={"anthropic-workspace-id": workspace} if workspace else None)


def cost(model, usage):
    pin, pout = PRICES.get(model, PRICES["claude-sonnet-5"])
    return round((usage.input_tokens * pin + usage.output_tokens * pout) / 1e6, 4)
