
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GROQ_VISION_MODEL = os.getenv("GROQ_VISION_MODEL", "qwen/qwen3.8-27b")


def get_groq_client() -> Groq:
    """Create and return an authenticated Groq client."""
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured in the environment.")

    return Groq(api_key=GROQ_API_KEY)


def get_groq_model() -> str:
    """Return the configured Groq model name."""
    return GROQ_MODEL


def get_groq_vision_model() -> str:
    """Return the configured multimodal Groq model name."""
    return GROQ_VISION_MODEL
