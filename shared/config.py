"""
Centralized configuration for model selection, rate limiting, and A2A endpoints.

Architecture specifies Pro for Orchestrator/Analyzer, Flash for others.
Using flash-lite everywhere for free tier compatibility (15 RPM, 1000 RPD).
"""

# pyrefly: ignore [missing-import]
from google.adk.models.google_llm import Gemini
# pyrefly: ignore [missing-import]
from google.genai import types

# Model configuration
# To use Vertex AI, model names must be prefixed with the project and location.
VERTEX_PREFIX = "projects/silver-osprey-494905-j2/locations/us-central1/publishers/google/models/"

def create_model(model_name: str) -> Gemini:
    return Gemini(
        model=f"{VERTEX_PREFIX}{model_name}",
        retry_options=types.HttpRetryOptions(attempts=5, initialDelay=8.0, expBase=2.0)
    )

MODELS = {
    "orchestrator": create_model("gemini-2.5-flash"),
    "enrichment":   create_model("gemini-2.5-flash"),
    "analyzer":     create_model("gemini-2.5-flash"),
    "report":       create_model("gemini-2.5-flash"),
}

# Rate limiting for Vertex AI quota
RATE_LIMIT_DELAY = 10.0       # 10s delay between agent steps
MAX_CONCURRENT_CLAIMS = 2     # 2 claims parallel = ~12 RPM (safe for 15 RPM limit)

# A2A Microservice Endpoints
A2A_ENDPOINTS = {
    "enrichment":  "http://localhost:8001",
    "analyzer":    "http://localhost:8002",
    "report":      "http://localhost:8003",
}
