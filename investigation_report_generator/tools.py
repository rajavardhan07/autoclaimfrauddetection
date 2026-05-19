"""
Investigation Report Generator Tools.

Formats fraud analysis results and enrichment data into structured
investigation reports suitable for SIU case files.
"""

import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def format_investigation_report(
    claim_id: str,
    claimant_name: str,
    loss_date: str,
    claimed_amount: float,
    policy_number: str,
    composite_score: float,
    confidence: str,
    priority_tier: str,
    pattern_results_json: str,
    enrichment_summary: str,
) -> str:
    """
    Generate a full Markdown investigation report for a flagged claim.

    Produces all 7 report sections: Case Header, Executive Summary,
    Pattern Analysis Detail, Evidence Summary Table, Recommended Actions,
    Risk Factors, and Claimant & Provider Profile.

    Args:
        claim_id: The claim identifier
        claimant_name: Name of the claimant
        loss_date: Loss date
        claimed_amount: Dollar amount claimed
        policy_number: Policy number
        composite_score: Weighted composite fraud score (0-100)
        confidence: Confidence level (high/medium/low)
        priority_tier: Priority tier (critical/high/medium/low)
        pattern_results_json: JSON string of all 4 pattern results
        enrichment_summary: Summary of enrichment data for this claim
    """
    try:
        patterns = json.loads(pattern_results_json) if isinstance(pattern_results_json, str) else pattern_results_json

        tier_emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(priority_tier, "⚪")

        # Priority score
        priority_result = _calc_priority(composite_score, claimed_amount)

        report = []

        # 1. Case Header
        report.append(f"# Investigation Report — {claim_id}\n")
        report.append(f"| Field | Value |")
        report.append(f"|-------|-------|")
        report.append(f"| **Claim ID** | {claim_id} |")
        report.append(f"| **Claimant** | {claimant_name} |")
        report.append(f"| **Loss Date** | {loss_date} |")
        report.append(f"| **Claimed Amount** | ${claimed_amount:,.2f} |")
        report.append(f"| **Policy** | {policy_number} |")
        report.append(f"| **Composite Fraud Score** | **{composite_score}** / 100 |")
        report.append(f"| **Priority Tier** | {tier_emoji} {priority_tier.upper()} |")
        report.append(f"| **Confidence** | {confidence.upper()} |")
        report.append(f"| **Investigation Priority** | {priority_result['priority_rank']} |")
        report.append(f"| **Estimated Exposure** | ${priority_result['estimated_exposure']:,.2f} |")
        report.append(f"| **Report Generated** | {datetime.now().strftime('%Y-%m-%d %H:%M')} |")
        report.append("")

        # 2. Executive Summary
        report.append("## Executive Summary\n")
        flagged_patterns = []
        for pname, presult in patterns.items():
            if isinstance(presult, dict) and presult.get("score", 0) > 40:
                flagged_patterns.append(f"{pname.replace('_', ' ').title()} (score: {presult['score']})")

        if flagged_patterns:
            report.append(
                f"This claim has been flagged with a composite fraud score of **{composite_score}** "
                f"({priority_tier.upper()} priority, {confidence.upper()} confidence). "
                f"The following patterns triggered significant scores: {', '.join(flagged_patterns)}. "
                f"Immediate investigation is recommended."
            )
        else:
            report.append(
                f"This claim scored **{composite_score}** and warrants monitoring. "
                f"No individual pattern reached the significant threshold, but the "
                f"combined indicators suggest enhanced review."
            )
        report.append("")

        # 3. Pattern Analysis Detail
        report.append("## Pattern Analysis Detail\n")
        for pname, presult in patterns.items():
            if not isinstance(presult, dict):
                continue
            pscore = presult.get("score", 0)
            pseverity = presult.get("severity", "clean")
            p_emoji = "🔴" if pscore >= 80 else "🟠" if pscore >= 60 else "🟡" if pscore >= 40 else "🟢"
            report.append(f"### {p_emoji} {pname.replace('_', ' ').title()} — Score: {pscore}/100 ({pseverity})\n")

            reasoning = presult.get("reasoning", "No reasoning provided.")
            report.append(f"**Analysis:** {reasoning}\n")

            p_evidence = presult.get("evidence", [])
            if p_evidence:
                report.append("**Evidence:**\n")
                for ev in p_evidence:
                    if isinstance(ev, dict):
                        report.append(f"- **{ev.get('indicator', 'N/A')}**: {ev.get('value', 'N/A')} "
                                      f"(Benchmark: {ev.get('benchmark', 'N/A')}, "
                                      f"Severity: {ev.get('severity', 'N/A')})")
                report.append("")

            excul = presult.get("exculpatory_factors", [])
            if excul:
                report.append(f"**Exculpatory factors:** {', '.join(excul)}\n")
            report.append("")

        # 4. Evidence Summary Table
        report.append("## Evidence Summary\n")
        report.append("| # | Evidence Item | Value | Severity | Pattern | Source |")
        report.append("|---|--------------|-------|----------|---------|--------|")
        ev_num = 1
        for pname, presult in patterns.items():
            if not isinstance(presult, dict):
                continue
            for ev in presult.get("evidence", []):
                if isinstance(ev, dict):
                    report.append(
                        f"| {ev_num} | {ev.get('indicator', 'N/A')} | "
                        f"{ev.get('value', 'N/A')} | {ev.get('severity', 'N/A')} | "
                        f"{pname.replace('_', ' ').title()} | {ev.get('source', 'N/A')} |"
                    )
                    ev_num += 1
        report.append("")

        # 5. Recommended Actions
        report.append("## Recommended Actions\n")
        actions = _generate_actions(patterns, claimant_name, claim_id)
        for i, action in enumerate(actions, 1):
            report.append(f"{i}. {action}")
        report.append("")

        # 6. Risk Factors
        report.append("## Risk Factors\n")
        all_evidence = []
        for pname, presult in patterns.items():
            if isinstance(presult, dict):
                for ev in presult.get("evidence", []):
                    if isinstance(ev, dict):
                        all_evidence.append(ev)

        major = [e for e in all_evidence if e.get("severity") == "major"]
        moderate = [e for e in all_evidence if e.get("severity") == "moderate"]

        if major:
            report.append("**Critical Risk Indicators:**")
            for e in major:
                report.append(f"- 🔴 {e['indicator']}: {e['value']}")
            report.append("")
        if moderate:
            report.append("**Notable Risk Indicators:**")
            for e in moderate:
                report.append(f"- 🟡 {e['indicator']}: {e['value']}")
            report.append("")

        # 7. Claimant & Provider Profile
        report.append("## Claimant & Provider Profile\n")
        report.append(enrichment_summary)
        report.append("")

        report.append("---\n*Report generated by AutoFraudDetection AI Pipeline*")

        return "\n".join(report)

    except Exception as e:
        logger.error(f"Error generating report for {claim_id}: {e}")
        return f"# Error Generating Report for {claim_id}\n\nError: {e}"


def calculate_priority_score(
    fraud_score: float,
    claim_amount: float,
) -> str:
    """
    Calculate investigation priority combining fraud score and claim amount.

    A high-value claim with a high fraud score is higher priority than
    a low-value claim with the same score.

    Args:
        fraud_score: Composite fraud score (0-100)
        claim_amount: Dollar amount of the claim
    """
    result = _calc_priority(fraud_score, claim_amount)
    return json.dumps(result)


def _calc_priority(fraud_score: float, claim_amount: float) -> dict:
    """Internal priority calculation."""
    estimated_exposure = claim_amount * (fraud_score / 100)
    priority_score = fraud_score * 0.6 + min(claim_amount / 1000, 40) * 0.4

    if priority_score >= 70:
        rank = "P1-Immediate"
    elif priority_score >= 50:
        rank = "P2-Urgent"
    elif priority_score >= 30:
        rank = "P3-Standard"
    else:
        rank = "P4-Monitor"

    return {
        "priority_score": round(priority_score, 1),
        "priority_rank": rank,
        "estimated_exposure": round(estimated_exposure, 2),
        "reasoning": f"Fraud score {fraud_score} × 60% + claim magnitude factor × 40% = {round(priority_score, 1)}"
    }


def _generate_actions(patterns: dict, claimant_name: str, claim_id: str) -> list:
    """Generate recommended investigative actions based on triggered patterns."""
    actions = []

    dup = patterns.get("duplicate_similar", {})
    if isinstance(dup, dict) and dup.get("score", 0) > 40:
        actions.append(f"Pull complete claim history for {claimant_name} from ISO ClaimSearch for cross-carrier duplicate check")
        actions.append(f"Compare loss descriptions across all prior claims for textual similarity analysis")

    timing = patterns.get("suspicious_timing", {})
    if isinstance(timing, dict) and timing.get("score", 0) > 40:
        actions.append(f"Request complete policy change audit trail from underwriting for {claim_id}")
        actions.append(f"Verify the vehicle was physically in the claimant's possession before the policy addition date")

    inflated = patterns.get("inflated_amounts", {})
    if isinstance(inflated, dict) and inflated.get("score", 0) > 40:
        actions.append(f"Request itemized repair invoice and compare line-item pricing to OEM MSRP")
        actions.append(f"Order independent vehicle inspection/appraisal to verify damage extent")

    provider = patterns.get("provider_network", {})
    if isinstance(provider, dict) and provider.get("score", 0) > 40:
        actions.append(f"Cross-reference provider billing across all 2024 claims to identify systematic overbilling")
        actions.append(f"Map the provider's referral network to identify potential fraud ring participants")

    if not actions:
        actions.append(f"Continue standard claim processing with enhanced monitoring")
        actions.append(f"Flag for re-review if additional claims from this claimant appear within 90 days")

    actions.append(f"Pull recorded statement from {claimant_name} regarding loss circumstances")

    return actions
