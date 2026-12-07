"""Where your models are. Override with environment variables."""
import os
CANARY_URL = os.environ.get("CANARY_URL", "http://127.0.0.1:11434")   # Ollama-style API for the small router model
CANARY_MODEL = os.environ.get("CANARY_MODEL", "phi4-mini")
MODEL_URL = os.environ.get("MODEL_URL", "http://127.0.0.1:11434")     # Ollama-style API for the chat model
MODEL = os.environ.get("MODEL", "")                                   # empty = use whatever is loaded
OPENAI_URL = os.environ.get("OPENAI_URL", "")                         # optional OpenAI-style server instead
