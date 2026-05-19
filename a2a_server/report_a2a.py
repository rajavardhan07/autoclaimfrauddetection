"""
A2A Report Generator Server — Native ADK Implementation.

Serves the Investigation Report Generator as an A2A-compliant microservice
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
from investigation_report_generator.agent import report_generator_agent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REPORT_AGENT_CARD = AgentCard(
    name="Investigation Report Generator Agent",
    description="Generates formatted investigation reports with evidence summaries.",
    version="1.0.0",
    default_input_modes=["text/plain"],
    default_output_modes=["text/plain"],
    capabilities=AgentCapabilities(streaming=False),
    url="http://localhost:8003",
    skills=[
        AgentSkill(
            id="generate_report",
            name="Generate Investigation Report",
            description="Takes claim data with fraud analysis results and generates a Markdown investigation report.",
            tags=["fraud", "insurance"]
        )
    ],
)

app = to_a2a(agent=report_generator_agent, agent_card=REPORT_AGENT_CARD)

if __name__ == "__main__":
    logger.info("A2A Report Generator Server starting on http://localhost:8003")
    uvicorn.run(app, host="127.0.0.1", port=8003)
