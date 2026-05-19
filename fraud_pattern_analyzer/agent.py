"""
Fraud Pattern Analyzer Agent — ADK Agent Definition.

Analyzes enriched claims across 4 fraud dimensions using CoT reasoning.
Each pattern produces a sub-score (0-100) and evidence list. The agent
then computes a weighted composite fraud score.
"""

# pyrefly: ignore [missing-import]
from google.adk.agents import Agent

from shared.prompt_manager import get_prompt
from shared.config import MODELS
from fraud_pattern_analyzer.tools import (
    analyze_duplicate_similar,
    analyze_suspicious_timing,
    analyze_inflated_amounts,
    analyze_provider_network,
    compute_fraud_composite_score,
)


# ─── Agent Definition ────────────────────────────────────────────────────────

analyzer_agent = Agent(
    name="fraud_pattern_analyzer",
    model=MODELS["analyzer"],
    description=(
        "Analyzes enriched commercial auto claims across 4 fraud patterns: "
        "Duplicate/Similar Claims, Suspicious Timing, Inflated Amounts, and "
        "Provider Network Anomalies. Uses Chain-of-Thought reasoning to "
        "evaluate evidence and produce composite fraud scores."
    ),
    instruction=get_prompt("analyzer", "system_instruction"),
    tools=[
        analyze_duplicate_similar,
        analyze_suspicious_timing,
        analyze_inflated_amounts,
        analyze_provider_network,
        compute_fraud_composite_score,
    ],
)
