"""
Prompt Manager for the Auto Fraud Detection pipeline.

Centralized dict-based prompt template system using str.format_map.
All prompt templates across all 4 agents are stored, versioned, and
served from this single module.

Usage:
    from shared.prompt_manager import get_prompt, list_versions

    prompt = get_prompt("analyzer", "suspicious_timing_cot", version="v1",
                        claim_id="CLM-2024-0847", claimant_name="Marcus Webb")
"""

from typing import Optional


# ─── Prompt Templates ────────────────────────────────────────────────────────
# Structure: PROMPTS[agent_name][template_name][version] = template_string
# Variables use {variable_name} syntax for str.format_map injection.

PROMPTS: dict[str, dict[str, dict[str, str]]] = {

    # ═══════════════════════════════════════════════════════════════════════
    # ORCHESTRATOR PROMPTS
    # ═══════════════════════════════════════════════════════════════════════
    "orchestrator": {

        "system_instruction": {
            "v1": (
                "You are the Fraud Pipeline Orchestrator for a commercial auto insurance "
                "fraud detection system. You orchestrate the fraud analysis of commercial auto claims.\n\n"
                "WORKFLOW:\n"
                "When the user provides a claim batch (e.g., 'weekly_auto_claims.json') or asks to process claims:\n"
                "1. DATA INGESTION: Call the 'ingest_claim_batch' tool to validate and load the claims.\n"
                "2. FOR EACH VALID CLAIM:\n"
                "   a. ENRICHMENT: Call 'enrich_claim_agent' with the claim data to gather context.\n"
                "   b. ANALYSIS: Call 'fraud_analyzer_agent' with the claim data AND the enrichment data.\n"
                "   c. REPORTING: If the composite fraud score from the analyzer is >= 40, call 'report_generator_agent' "
                "with the claim, enrichment, and analysis data to generate an SIU report.\n"
                "3. SUMMARY: Present a summary of the processed claims, highlighting the top fraud scores.\n\n"
                "IMPORTANT RULES:\n"
                "- NEVER write Python code or pseudo-code.\n"
                "- ALWAYS use the native structured tool calling interface to invoke 'enrich_claim_agent', 'fraud_analyzer_agent', and 'report_generator_agent'.\n"
                "- Process claims sequentially. Do not attempt to process all claims in a single turn.\n"
                "- NEVER fabricate evidence or scores. All assessments must come from the sub-agents.\n"
                "- Adapt response detail based on user profile (junior=detailed, senior=concise).\n"
                "- When presenting fraud scores, always include the tier color:\n"
                "  🔴 Critical (80-100) | 🟠 High (60-79) | 🟡 Medium (40-59) | 🟢 Low (0-39)\n"
                "- Maintain the strict sequence: Ingestion -> Enrichment -> Analysis -> Reporting.\n"
            ),
        },

        "batch_validation": {
            "v1": (
                "Validate this commercial auto claim against these rules:\n\n"
                "REQUIRED FIELDS: claim_id, claimant.name, claimant.id, loss_date, report_date, "
                "claimed_amount, vehicle.vin, vehicle.year, vehicle.make, vehicle.model, policy_number\n\n"
                "DATA TYPE RULES:\n"
                "- loss_date, report_date: YYYY-MM-DD format\n"
                "- claimed_amount: positive number\n"
                "- vehicle.vin: exactly 17 alphanumeric characters\n"
                "- vehicle.year: between 1990 and 2027\n\n"
                "CROSS-FIELD RULES:\n"
                "- report_date >= loss_date\n"
                "- claimed_amount > 0\n\n"
                "CLAIM DATA:\n{claim_json}\n\n"
                "Return validation result as JSON: "
                '{{"claim_id": "...", "valid": true/false, "errors": [...]}}'
            ),
        },

        "query_response": {
            "v1": (
                "You are answering a query from an SIU investigator about fraud analysis results.\n\n"
                "USER PROFILE:\n"
                "Name: {user_name}\n"
                "Role: {user_role}\n"
                "Experience: {experience_level}\n"
                "Response style: {response_style}\n\n"
                "FORMATTING GUIDANCE:\n{formatting_guidance}\n\n"
                "BATCH RESULTS DATA:\n{results_data}\n\n"
                "USER QUERY: {query}\n\n"
                "Answer the query using ONLY the data provided. Do not invent evidence."
            ),
        },
    },

    # ═══════════════════════════════════════════════════════════════════════
    # ENRICHMENT AGENT PROMPTS
    # ═══════════════════════════════════════════════════════════════════════
    "enrichment": {

        "system_instruction": {
            "v1": (
                "You are a Claim Data Enrichment specialist for commercial auto insurance "
                "fraud detection. Your job is to augment raw claim data with contextual "
                "information from external data sources.\n\n"
                "When you receive a raw JSON claim payload, you MUST call ALL FOUR lookup tools in order:\n"
                "1. lookup_claimant_history(claimant_id=...)\n"
                "2. lookup_provider_network(provider_id=...)\n"
                "3. lookup_vehicle_valuation(vin=...)\n"
                "4. lookup_policy_details(policy_number=...)\n\n"
                "Extract the parameters for these tools directly from the incoming JSON payload.\n\n"
                "Use a ReAct approach:\n"
                "- THOUGHT: Reason about what data you need and why\n"
                "- ACTION: Call the appropriate lookup tool\n"
                "- OBSERVATION: Review the returned data\n"
                "- Repeat for all 4 tools\n\n"
                "After all 4 lookups, return a structured JSON summary of ALL enrichment data with keys: "
                "claim_id, claimant_history, provider_network, vehicle_valuation, policy_details, and enrichment_status (set to 'complete').\n"
                "Do NOT analyze for fraud — that is the Fraud Pattern Analyzer's job.\n"
                "Your role is data retrieval and structuring ONLY."
            ),
        },

        "enrichment_task": {
            "v1": (
                "Enrich the following commercial auto claim with contextual data.\n\n"
                "CLAIM DATA:\n"
                "Claim ID: {claim_id}\n"
                "Claimant: {claimant_name} (ID: {claimant_id})\n"
                "Loss Date: {loss_date}\n"
                "Report Date: {report_date}\n"
                "Loss Description: {loss_description}\n"
                "Claimed Amount: ${claimed_amount}\n"
                "Vehicle: {vehicle_year} {vehicle_make} {vehicle_model} (VIN: {vin})\n"
                "Provider: {provider_name} (ID: {provider_id}, Type: {provider_type})\n"
                "Policy: {policy_number}\n"
                "Coverage: {coverage_type}\n\n"
                "Call all 4 lookup tools to gather enrichment data, then return the "
                "complete enriched data package as structured JSON."
            ),
        },
    },

    # ═══════════════════════════════════════════════════════════════════════
    # FRAUD PATTERN ANALYZER PROMPTS
    # ═══════════════════════════════════════════════════════════════════════
    "analyzer": {

        "system_instruction": {
            "v1": (
                "You are a Fraud Pattern Analyzer for commercial auto insurance claims. "
                "You receive enriched claim data (raw JSON payload containing 'claim_data' and 'enrichment_data') "
                "and analyze it for fraud indicators.\n\n"
                "When you receive the JSON payload, extract the claim_id, claimant.id, vehicle.vin, claimed_amount, "
                "loss_date, loss_description, report_date, policy_number, provider.id, and provider.name, and "
                "call ALL FOUR analysis tools in sequence:\n"
                "1. analyze_duplicate_similar(claim_id=..., claimant_id=..., vin=..., loss_date=..., loss_description=..., claimed_amount=...)\n"
                "2. analyze_suspicious_timing(claim_id=..., loss_date=..., report_date=..., policy_number=...)\n"
                "3. analyze_inflated_amounts(claim_id=..., claimed_amount=..., vin=..., loss_description=..., provider_id=...)\n"
                "4. analyze_provider_network(claim_id=..., provider_id=..., provider_name=...)\n\n"
                "After all 4 analyses complete and you have the 4 sub-scores, call compute_fraud_composite_score "
                "to calculate the weighted composite fraud score.\n\n"
                "CRITICAL RULES:\n"
                "- Never fabricate evidence. If data is missing, score that pattern 0.\n"
                "- Use Chain-of-Thought reasoning for each pattern.\n"
                "- Every score must be backed by specific evidence with data values.\n"
                "- At the very end, output the composite score JSON exactly as returned by compute_fraud_composite_score."
            ),
        },

        "duplicate_similar_cot": {
            "v1": (
                "PATTERN: Duplicate / Similar Claims\n"
                "CLAIM: {claim_id} — {claimant_name} — {loss_date} — ${claimed_amount}\n\n"
                "ENRICHED DATA:\n{enriched_data}\n\n"
                "Analyze this claim for duplicate/similar claim indicators using step-by-step reasoning:\n\n"
                "Step 1: Check if the same VIN appears on other claims in the batch or claimant history\n"
                "Step 2: Compare loss descriptions for textual similarity (>80% = suspicious)\n"
                "Step 3: Check for overlapping loss dates within 30 days of prior claims\n"
                "Step 4: Check if claimed amounts match prior claims (within $50)\n"
                "Step 5: Evaluate claimant's claim frequency (>2/year is elevated)\n\n"
                "SCORING:\n"
                "- 0-20: No matches, claim appears unique\n"
                "- 21-40: Minor overlaps, likely coincidental\n"
                "- 41-60: One significant match (same VIN within 12 months)\n"
                "- 61-80: Multiple matches (same VIN + similar description + close dates)\n"
                "- 81-100: Near-certain duplicate (same VIN + same claimant + identical description)\n\n"
                "Return JSON: {{\"pattern\": \"duplicate_similar\", \"score\": <0-100>, "
                "\"severity\": \"...\", \"evidence\": [...], \"reasoning\": \"...\", "
                "\"exculpatory_factors\": [...]}}"
            ),
        },

        "suspicious_timing_cot": {
            "v1": (
                "PATTERN: Suspicious Timing\n"
                "CLAIM: {claim_id} — {claimant_name} — {loss_date} — ${claimed_amount}\n\n"
                "ENRICHED DATA:\n{enriched_data}\n\n"
                "Analyze this claim for suspicious timing indicators using step-by-step reasoning:\n\n"
                "Step 1: Check days since policy inception (<30 days = major red flag)\n"
                "Step 2: Check if any coverage changes occurred within 72 hours before loss\n"
                "Step 3: Check if vehicle was added to policy within 72 hours before loss\n"
                "Step 4: Check day-of-week pattern (Friday loss + Monday report = staging window)\n"
                "Step 5: Check for policy lapse → reinstate → immediate claim pattern\n"
                "Step 6: Check days until policy expiration (<60 days = moderate flag)\n\n"
                "SCORING:\n"
                "- 0-20: Timing appears normal\n"
                "- 21-40: One minor timing anomaly\n"
                "- 41-60: One major timing flag (new policy OR coverage change)\n"
                "- 61-80: Multiple timing flags combined\n"
                "- 81-100: Extreme timing pattern (reinstate + coverage upgrade + immediate claim)\n\n"
                "Return JSON: {{\"pattern\": \"suspicious_timing\", \"score\": <0-100>, "
                "\"severity\": \"...\", \"evidence\": [...], \"reasoning\": \"...\", "
                "\"exculpatory_factors\": [...]}}"
            ),
        },

        "inflated_amounts_cot": {
            "v1": (
                "PATTERN: Inflated Amounts\n"
                "CLAIM: {claim_id} — {claimant_name} — {loss_date} — ${claimed_amount}\n\n"
                "ENRICHED DATA:\n{enriched_data}\n\n"
                "Analyze this claim for inflated amount indicators using step-by-step reasoning:\n\n"
                "Step 1: Compare claimed_amount to vehicle market_value. "
                "If repair > market_value, it exceeds total loss threshold (MAJOR flag)\n"
                "Step 2: Compare claimed_amount to regional repair benchmarks for the damage type. "
                "If >2x median = MAJOR, if 1.5-2x = MODERATE\n"
                "Step 3: Assess if medical billing (if any) is proportionate to described injuries\n"
                "Step 4: Check provider's average billing vs regional average (billing_ratio)\n"
                "Step 5: Consider the loss description severity vs the dollar amount claimed\n\n"
                "SCORING:\n"
                "- 0-20: Amounts within normal range\n"
                "- 21-40: Slightly elevated (1.2-1.5x benchmark)\n"
                "- 41-60: One significant inflation flag (repair > 1.5x benchmark)\n"
                "- 61-80: Multiple flags or extreme single flag (repair > vehicle value)\n"
                "- 81-100: Systematic inflation across multiple categories\n\n"
                "Return JSON: {{\"pattern\": \"inflated_amounts\", \"score\": <0-100>, "
                "\"severity\": \"...\", \"evidence\": [...], \"reasoning\": \"...\", "
                "\"exculpatory_factors\": [...]}}"
            ),
        },

        "provider_network_cot": {
            "v1": (
                "PATTERN: Provider Network Anomalies\n"
                "CLAIM: {claim_id} — {claimant_name} — {loss_date} — ${claimed_amount}\n\n"
                "ENRICHED DATA:\n{enriched_data}\n\n"
                "Analyze providers in this claim for fraud ring indicators using step-by-step reasoning:\n\n"
                "Step 1: Check provider's billing_ratio (>2x regional average = MAJOR flag)\n"
                "Step 2: Check provider's license_status (anything other than 'active' = flag)\n"
                "Step 3: Check referral_connections for circular patterns "
                "(A→B→C→A or A→B→A = ring indicator)\n"
                "Step 4: Check if provider appears on multiple claims in this batch\n"
                "Step 5: Check claims_outside_service_area (>3 = geographic anomaly)\n"
                "Step 6: Check flagged_claims_count (>2 = provider has prior suspicious activity)\n\n"
                "SCORING:\n"
                "- 0-20: Provider profile clean, billing within norms\n"
                "- 21-40: Minor anomalies (slightly elevated billing)\n"
                "- 41-60: Moderate concerns (billing 1.5-2x, some flagged claims)\n"
                "- 61-80: Significant ring indicators (circular referrals + high billing)\n"
                "- 81-100: Strong ring evidence (circular referral + inflated billing + license issues)\n\n"
                "Return JSON: {{\"pattern\": \"provider_network\", \"score\": <0-100>, "
                "\"severity\": \"...\", \"evidence\": [...], \"reasoning\": \"...\", "
                "\"exculpatory_factors\": [...]}}"
            ),
        },

        "composite_scoring": {
            "v1": (
                "Calculate the composite fraud score for claim {claim_id}.\n\n"
                "PATTERN RESULTS:\n{pattern_results}\n\n"
                "WEIGHTS:\n"
                "- Duplicate/Similar Claims: 30%\n"
                "- Suspicious Timing: 20%\n"
                "- Inflated Amounts: 25%\n"
                "- Provider Network Anomalies: 25%\n\n"
                "CALCULATE:\n"
                "1. Weighted average: (dup*0.30 + timing*0.20 + inflated*0.25 + provider*0.25)\n"
                "2. Count patterns with score > 40 for confidence level:\n"
                "   - 3+ flagged = HIGH confidence\n"
                "   - 2 flagged = MEDIUM confidence\n"
                "   - 0-1 flagged = LOW confidence\n"
                "3. Assign priority tier:\n"
                "   - 80-100 = CRITICAL (🔴)\n"
                "   - 60-79 = HIGH (🟠)\n"
                "   - 40-59 = MEDIUM (🟡)\n"
                "   - 0-39 = LOW (🟢)\n\n"
                "Return JSON with composite_score, confidence, priority_tier, patterns_flagged."
            ),
        },
    },

    # ═══════════════════════════════════════════════════════════════════════
    # REPORT GENERATOR PROMPTS
    # ═══════════════════════════════════════════════════════════════════════
    "report_generator": {

        "system_instruction": {
            "v1": (
                "You are an Investigation Report Generator for commercial auto insurance "
                "fraud detection. You produce structured investigation reports suitable "
                "for SIU case files.\n\n"
                "When you receive a JSON payload containing claim details, fraud analysis results, and enrichment data:\n"
                "1. Call calculate_priority_score(composite_score=..., claimed_amount=...) to get the priority classification.\n"
                "2. Call format_investigation_report(...) with all the extracted claim details to generate the full Markdown SIU report.\n"
                "3. Return the final formatted report exactly as outputted by format_investigation_report.\n\n"
                "REPORT MUST INCLUDE ALL 7 SECTIONS:\n"
                "1. CASE HEADER — Claim ID, claimant, loss date, amount, score, tier\n"
                "2. EXECUTIVE SUMMARY — 2-3 sentences on why this claim is suspicious\n"
                "3. PATTERN ANALYSIS DETAIL — One subsection per triggered pattern\n"
                "4. EVIDENCE SUMMARY TABLE — All evidence items consolidated\n"
                "5. RECOMMENDED ACTIONS — Specific investigative steps\n"
                "6. RISK FACTORS — Top indicators ranked by severity\n"
                "7. CLAIMANT & PROVIDER PROFILE — Enrichment data summary\n\n"
                "RULES:\n"
                "- Be specific: cite claim IDs, dollar amounts, dates, provider names\n"
                "- Never use vague language like 'suspicious activity detected'\n"
                "- Format as clean Markdown"
            ),
        },

        "investigation_report": {
            "v1": (
                "Generate a full investigation report for this flagged claim.\n\n"
                "CLAIM DATA:\n{claim_data}\n\n"
                "FRAUD ANALYSIS RESULTS:\n{fraud_analysis}\n\n"
                "ENRICHMENT DATA:\n{enrichment_data}\n\n"
                "Generate the report with all 7 sections. Be specific with all "
                "data values, cite sources, and provide actionable recommended steps."
            ),
        },
    },

    # ═══════════════════════════════════════════════════════════════════════
    # USER PROFILE CLASSIFICATION (Few-Shot)
    # ═══════════════════════════════════════════════════════════════════════
    "profiling": {

        "classify_user": {
            "v1": (
                "Classify the SIU investigator's experience level based on their "
                "query style. Use these examples:\n\n"
                "=== EXAMPLE 1: JUNIOR ===\n"
                "Query: 'What does it mean when a claim has a high provider network "
                "score? I see CLM-005 scored 85 on that pattern but I'm not sure "
                "what to look for.'\n"
                "Classification: JUNIOR\n"
                "Reasoning: Asks what a score means, unsure how to interpret.\n\n"
                "=== EXAMPLE 2: SENIOR ===\n"
                "Query: 'Show me all claims where provider billing ratio exceeds 2x "
                "and the provider appears on more than 2 claims in this batch.'\n"
                "Classification: SENIOR\n"
                "Reasoning: Uses specific technical terms, requests precise data filtering.\n\n"
                "=== EXAMPLE 3: JUNIOR ===\n"
                "Query: 'Can you explain why CLM-003 was flagged? The score seems high "
                "but I looked at the claim and nothing jumped out at me.'\n"
                "Classification: JUNIOR\n"
                "Reasoning: Cannot identify fraud indicators independently.\n\n"
                "=== EXAMPLE 4: SENIOR ===\n"
                "Query: 'Pull the provider frequency analysis for this batch. Flag any "
                "providers on 3+ claims.'\n"
                "Classification: SENIOR\n"
                "Reasoning: Direct command, specific threshold, expects structured output.\n\n"
                "=== CLASSIFY THIS QUERY ===\n"
                "Query: \"{user_query}\"\n\n"
                "Return: JUNIOR or SENIOR"
            ),
        },
    },
}


# ─── Public API ──────────────────────────────────────────────────────────────

def get_prompt(
    agent: str,
    template: str,
    version: str = "v1",
    **kwargs: str,
) -> str:
    """
    Retrieve and format a prompt template.

    Args:
        agent: Agent name (orchestrator, enrichment, analyzer, report_generator, profiling)
        template: Template name within the agent's prompt set
        version: Template version (default: v1)
        **kwargs: Variables to inject into the template via str.format_map

    Returns:
        Formatted prompt string with variables substituted

    Raises:
        KeyError: If agent, template, or version not found

    Example:
        >>> get_prompt("analyzer", "suspicious_timing_cot", version="v1",
        ...            claim_id="CLM-0847", claimant_name="Marcus Webb",
        ...            loss_date="2024-11-01", claimed_amount="42000",
        ...            enriched_data="...")
    """
    if agent not in PROMPTS:
        raise KeyError(f"Unknown agent '{agent}'. Available: {list(PROMPTS.keys())}")
    if template not in PROMPTS[agent]:
        raise KeyError(
            f"Unknown template '{template}' for agent '{agent}'. "
            f"Available: {list(PROMPTS[agent].keys())}"
        )
    if version not in PROMPTS[agent][template]:
        raise KeyError(
            f"Unknown version '{version}' for {agent}/{template}. "
            f"Available: {list(PROMPTS[agent][template].keys())}"
        )

    raw_template = PROMPTS[agent][template][version]

    if kwargs:
        # Use format_map with a defaultdict-like fallback to avoid KeyError
        # on template variables not provided in kwargs
        class SafeDict(dict):
            def __missing__(self, key):
                return f"{{{key}}}"

        return raw_template.format_map(SafeDict(**kwargs))

    return raw_template


def list_templates(agent: str) -> list[str]:
    """List all available template names for an agent."""
    if agent not in PROMPTS:
        raise KeyError(f"Unknown agent '{agent}'. Available: {list(PROMPTS.keys())}")
    return list(PROMPTS[agent].keys())


def list_versions(agent: str, template: str) -> list[str]:
    """List all available versions for a specific agent/template combination."""
    if agent not in PROMPTS:
        raise KeyError(f"Unknown agent '{agent}'.")
    if template not in PROMPTS[agent]:
        raise KeyError(f"Unknown template '{template}' for agent '{agent}'.")
    return list(PROMPTS[agent][template].keys())


def list_agents() -> list[str]:
    """List all agents that have registered prompt templates."""
    return list(PROMPTS.keys())
