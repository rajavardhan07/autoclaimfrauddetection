"""
Claim Data Enrichment Agent — ADK Agent Definition.

This agent takes raw claim data and enriches it by calling 4 lookup tools
to gather contextual information from external databases. It uses the
ReAct pattern (Thought -> Action -> Observation) to systematically
query each data source.

This agent is used as a sub-agent by the Fraud Pipeline Orchestrator.
It can also be tested standalone via `adk web`.
"""

# pyrefly: ignore [missing-import]
from google.adk.agents import Agent

from shared.prompt_manager import get_prompt
from shared.config import MODELS
from claim_data_enrichment.tools import (
    lookup_claimant_history,
    lookup_provider_network,
    lookup_vehicle_valuation,
    lookup_policy_details,
)


# ─── Agent Definition ────────────────────────────────────────────────────────

enrichment_agent = Agent(
    name="claim_data_enrichment",
    model=MODELS["enrichment"],
    description=(
        "Enriches raw commercial auto insurance claims with contextual data "
        "from claimant history, provider network, vehicle valuation, and "
        "policy administration databases. Does NOT perform fraud analysis — "
        "only gathers and structures data for downstream analysis."
    ),
    instruction=get_prompt("enrichment", "system_instruction"),
    tools=[
        lookup_claimant_history,
        lookup_provider_network,
        lookup_vehicle_valuation,
        lookup_policy_details,
    ],
)
