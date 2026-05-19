"""
Fraud Pipeline Orchestrator Agent — Native ADK Agent Definition.

The root agent that serves as the entry point for `adk web`.
Handles batch fraud detection pipeline orchestration and SIU query chat.
Delegates to remote sub-agents for enrichment, analysis, and reporting
via the Native ADK RemoteA2aAgent pattern.
"""

#Ignore unused imports
# pyrefly: ignore [missing-import]
from google.adk.agents import Agent
# pyrefly: ignore [missing-import]
from google.adk.tools import AgentTool
# pyrefly: ignore [missing-import]
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent
from fraud_pipeline_orchestrator.tools import (
    ingest_claim_batch,
    get_pipeline_status,
    query_batch_results,
)
from pathlib import Path
from dotenv import load_dotenv

# Load .env BEFORE setting up tracing so credentials are available
_project_root = Path(__file__).parent.parent
load_dotenv(_project_root / ".env")

from shared.tracing import setup_tracing
setup_tracing()

from shared.prompt_manager import get_prompt
from shared.config import MODELS

import json

# Load user profiles to append to system instruction
_PROFILES_PATH = _project_root / "data" / "user_profiles.json"
try:
    with open(_PROFILES_PATH, "r") as f:
        _profiles = json.load(f)
        _profiles_text = "\n\nUSER PROFILES AND FORMATTING GUIDELINES:\n"
        for key, p in _profiles.items():
            _profiles_text += f"- {p['name']} ({p['role']}): {p['formatting_guidance']}\n"
except Exception:
    _profiles_text = ""

# ─── Remote Agent Definitions ────────────────────────────────────────────────

enrichment_remote = RemoteA2aAgent(
    name="enrich_claim_agent",
    description="Enriches raw commercial auto claims with contextual data (Claimant, Provider, Vehicle, Policy).",
    agent_card="http://localhost:8001/.well-known/agent-card.json"
)

analyzer_remote = RemoteA2aAgent(
    name="fraud_analyzer_agent",
    description="Analyzes enriched claims across 4 specific fraud patterns.",
    agent_card="http://localhost:8002/.well-known/agent-card.json"
)

report_remote = RemoteA2aAgent(
    name="report_generator_agent",
    description="Generates final markdown investigation reports for claims with composite scores >= 40.",
    agent_card="http://localhost:8003/.well-known/agent-card.json"
)

# ─── Root Agent Definition ───────────────────────────────────────────────────

root_agent = Agent(
    name="fraud_pipeline_orchestrator",
    model=MODELS["orchestrator"],
    description=(
        "Commercial auto insurance fraud detection pipeline orchestrator. "
        "Ingests claim batches, autonomously orchestrates the fraud analysis sequence, "
        "and provides an SIU investigator query interface."
    ),
    instruction=get_prompt("orchestrator", "system_instruction") + _profiles_text,
    tools=[
        ingest_claim_batch,
        get_pipeline_status,
        query_batch_results,
        AgentTool(agent=enrichment_remote),
        AgentTool(agent=analyzer_remote),
        AgentTool(agent=report_remote),
    ],
)
