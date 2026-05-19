"""
A2A Enrichment Server — Native ADK Implementation.

Serves the Claim Data Enrichment Agent as an A2A-compliant microservice
using the Native ADK `to_a2a` wrapper.
"""

import logging
import os
import sys
from pathlib import Path

# Load .env BEFORE any Google imports so credentials are available
from dotenv import load_dotenv
_project_root = Path(__file__).parent.parent
load_dotenv(_project_root / ".env")

# Enable Arize tracing so this agent's LLM calls appear in the trace waterfall
sys.path.insert(0, str(_project_root))
from shared.tracing import setup_tracing
setup_tracing()

import uvicorn
# pyrefly: ignore [missing-import]
from a2a.types import AgentCard, AgentCapabilities, AgentSkill, AgentInterface
# pyrefly: ignore [missing-import]
from google.adk.a2a.utils.agent_to_a2a import to_a2a
from claim_data_enrichment.agent import enrichment_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

ENRICHMENT_AGENT_CARD = AgentCard(
    name="Claim Data Enrichment Agent",
    description="Enriches raw commercial auto insurance claims with contextual data.",
    version="1.0.0",
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    capabilities=AgentCapabilities(streaming=False),
    url="http://localhost:8001",
    skills=[
        AgentSkill(
            id="enrich_claim",
            name="Enrich Insurance Claim",
            description="Takes a raw claim JSON and augments it.",
            tags=["fraud", "insurance"]
        )
    ],
)

app = to_a2a(agent=enrichment_agent, agent_card=ENRICHMENT_AGENT_CARD)

if __name__ == "__main__":
    logger.info("A2A Enrichment Server starting on http://localhost:8001")
    uvicorn.run(app, host="127.0.0.1", port=8001)
