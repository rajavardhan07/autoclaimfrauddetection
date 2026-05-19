"""
Investigation Report Generator Agent — ADK Agent Definition.

Produces formatted investigation reports with evidence summaries,
recommended actions, and priority classification for flagged claims.
"""

# pyrefly: ignore [missing-import]
from google.adk.agents import Agent

from shared.prompt_manager import get_prompt
from shared.config import MODELS
from investigation_report_generator.tools import (
    format_investigation_report,
    calculate_priority_score,
)


# ─── Agent Definition ────────────────────────────────────────────────────────

report_generator_agent = Agent(
    name="investigation_report_generator",
    model=MODELS["report"],
    description=(
        "Generates formatted investigation reports with evidence summaries, "
        "recommended actions, and priority classification for commercial auto "
        "insurance fraud claims scoring Medium or above (≥40). Reports are "
        "formatted as Markdown suitable for SIU case files."
    ),
    instruction=get_prompt("report_generator", "system_instruction"),
    tools=[
        format_investigation_report,
        calculate_priority_score,
    ],
)
