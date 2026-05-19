"""
Fraud Pattern Analyzer Tools — 4 pattern analysis + composite scoring.

Each tool performs deterministic fraud pattern analysis by reading enriched
data from mock databases and applying rule-based scoring with evidence
collection. The LLM calls these tools and uses CoT reasoning to interpret
the results.
"""

import json
import logging
from pathlib import Path
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).parent.parent
MOCK_DATA_DIR = PROJECT_ROOT / "mock_data"


def _load_json(filename: str) -> dict:
    filepath = MOCK_DATA_DIR / filename
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── Tool 1: Duplicate / Similar Claims ─────────────────────────────────────

def analyze_duplicate_similar(
    claim_id: str,
    claimant_id: str,
    vin: str,
    loss_date: str,
    loss_description: str,
    claimed_amount: float,
) -> str:
    """
    Analyze a claim for duplicate or similar claim indicators.

    Checks for: same VIN on prior claims, similar loss descriptions,
    overlapping loss dates within 30 days, matching claimed amounts,
    and elevated claim frequency. Returns a JSON result with score,
    evidence list, and reasoning.

    Args:
        claim_id: The claim identifier (e.g., "CLM-2024-0847")
        claimant_id: The claimant identifier (e.g., "C-4821")
        vin: Vehicle Identification Number
        loss_date: Loss date in YYYY-MM-DD format
        loss_description: Free-text loss narrative
        claimed_amount: Dollar amount claimed
    """
    try:
        claimant_data = _load_json("claimant_histories.json")
        history = claimant_data.get(claimant_id, {})
        evidence = []
        score = 0

        prior_claims = history.get("prior_claims", [])
        freq = history.get("claim_frequency_per_year", 0)
        assoc_vehicles = history.get("associated_vehicles", [])

        # Check VIN matches in prior claims
        vin_matches = []
        for vc in assoc_vehicles:
            if vc.get("vin") == vin:
                vin_matches.append(vc)

        vin_prior_claims = [
            pc for pc in prior_claims
            if any(v.get("vin") == vin for v in assoc_vehicles)
        ]

        # Check if same VIN appears in prior claims on this vehicle
        vehicle_data = _load_json("vehicle_valuations.json")
        vin_record = vehicle_data.get(vin, {})
        prior_vin_claims = vin_record.get("prior_claims_on_vin", [])
        if len(prior_vin_claims) > 0:
            score += 25
            evidence.append({
                "indicator": "Same VIN has prior claims",
                "value": f"{len(prior_vin_claims)} prior claim(s) on VIN {vin}",
                "benchmark": "Multiple claims on same vehicle = suspicious",
                "severity": "major",
                "source": "vehicle_valuation"
            })

        # Check all prior claims by same loss type pattern
        same_type_claims = [pc for pc in prior_claims if pc.get("loss_type") == "collision"]
        if len(same_type_claims) >= 2:
            score += 15
            evidence.append({
                "indicator": "Claimant has repeated same-type claims",
                "value": f"{len(same_type_claims)} prior collision claims",
                "benchmark": "Pattern of repeated similar loss types",
                "severity": "moderate",
                "source": "claimant_history"
            })

        if len(prior_claims) > 0:
            # Check for description similarity with prior claims
            for pc in prior_claims:
                pc_desc = pc.get("loss_description", "")
                # Simple keyword overlap for similarity
                words_current = set(loss_description.lower().split())
                words_prior = set(pc_desc.lower().split()) if pc_desc else set()
                if words_current and words_prior:
                    overlap = len(words_current & words_prior)
                    total = len(words_current | words_prior)
                    similarity = (overlap / total * 100) if total > 0 else 0
                else:
                    similarity = 0

                if similarity > 80:
                    score += 30
                    evidence.append({
                        "indicator": "High description similarity with prior claim",
                        "value": f"{similarity:.0f}% similarity with {pc['claim_id']}",
                        "benchmark": ">80% = suspicious",
                        "severity": "major",
                        "source": "claimant_history"
                    })
                elif similarity > 50:
                    score += 10
                    evidence.append({
                        "indicator": "Moderate description similarity with prior claim",
                        "value": f"{similarity:.0f}% similarity with {pc['claim_id']}",
                        "benchmark": ">50% = notable",
                        "severity": "moderate",
                        "source": "claimant_history"
                    })

                # Check date proximity
                try:
                    current_date = datetime.strptime(loss_date, "%Y-%m-%d")
                    prior_date = datetime.strptime(pc["loss_date"], "%Y-%m-%d")
                    days_apart = abs((current_date - prior_date).days)
                    if days_apart <= 30:
                        score += 25
                        evidence.append({
                            "indicator": "Loss dates within 30 days of prior claim",
                            "value": f"{days_apart} days apart from {pc['claim_id']}",
                            "benchmark": "<=30 days = suspicious overlap",
                            "severity": "major",
                            "source": "claimant_history"
                        })
                    elif days_apart <= 90:
                        score += 10
                        evidence.append({
                            "indicator": "Loss dates within 90 days of prior claim",
                            "value": f"{days_apart} days apart from {pc['claim_id']}",
                            "benchmark": "<=90 days = notable proximity",
                            "severity": "moderate",
                            "source": "claimant_history"
                        })
                except (ValueError, KeyError):
                    pass

                # Check amount similarity
                prior_amt = pc.get("claimed_amount", 0)
                if prior_amt > 0 and abs(claimed_amount - prior_amt) <= 50:
                    score += 15
                    evidence.append({
                        "indicator": "Identical claimed amounts on different claims",
                        "value": f"${claimed_amount:,.0f} vs ${prior_amt:,.0f} on {pc['claim_id']}",
                        "benchmark": "Within $50 = suspicious match",
                        "severity": "moderate",
                        "source": "claimant_history"
                    })

        # Check claim frequency
        if freq > 2.0:
            score += 15
            evidence.append({
                "indicator": "Elevated claim frequency",
                "value": f"{freq:.1f} claims/year",
                "benchmark": "Normal: <2 claims/year",
                "severity": "minor" if freq <= 3.0 else "moderate",
                "source": "claimant_history"
            })

        # Check prior fraud flags
        prior_flags = history.get("prior_fraud_flags", 0)
        if prior_flags > 0:
            score += 10
            evidence.append({
                "indicator": "Claimant has prior fraud flags",
                "value": f"{prior_flags} prior fraud flag(s)",
                "benchmark": "0 = clean history",
                "severity": "moderate",
                "source": "claimant_history"
            })

        score = min(score, 100)

        if score >= 81:
            severity = "critical"
        elif score >= 61:
            severity = "significant"
        elif score >= 41:
            severity = "notable"
        elif score >= 21:
            severity = "minor"
        else:
            severity = "clean"

        return json.dumps({
            "pattern": "duplicate_similar",
            "score": score,
            "severity": severity,
            "evidence": evidence,
            "reasoning": f"Analyzed {len(prior_claims)} prior claims for claimant {claimant_id}. "
                         f"Claim frequency: {freq:.1f}/year. Prior fraud flags: {prior_flags}. "
                         f"Score: {score}/100.",
            "exculpatory_factors": [] if score > 20 else ["No significant duplicate indicators found"]
        })

    except Exception as e:
        logger.error(f"Error in duplicate analysis for {claim_id}: {e}")
        return json.dumps({
            "pattern": "duplicate_similar", "score": 0, "severity": "clean",
            "evidence": [], "reasoning": f"Analysis error: {e}",
            "exculpatory_factors": ["Analysis could not be completed"]
        })


# ─── Tool 2: Suspicious Timing ──────────────────────────────────────────────

def analyze_suspicious_timing(
    claim_id: str,
    loss_date: str,
    report_date: str,
    policy_number: str,
) -> str:
    """
    Analyze a claim for suspicious timing indicators.

    Checks for: claim filed near policy inception (<30 days), near
    expiration (<60 days), Friday loss with Monday report (staging
    window), coverage changes within 72 hours before loss, and
    policy lapse/reinstatement patterns.

    Args:
        claim_id: The claim identifier
        loss_date: Loss date in YYYY-MM-DD format
        report_date: Report date in YYYY-MM-DD format
        policy_number: The policy identifier
    """
    try:
        policy_data = _load_json("policy_details.json")
        policy = policy_data.get(policy_number, {})
        evidence = []
        score = 0

        loss_dt = datetime.strptime(loss_date, "%Y-%m-%d")
        report_dt = datetime.strptime(report_date, "%Y-%m-%d")

        # Check days since inception
        days_since = policy.get("days_since_inception", 999)
        if days_since <= 30:
            score += 30
            evidence.append({
                "indicator": "Claim within 30 days of policy inception",
                "value": f"{days_since} days since inception",
                "benchmark": "Critical threshold: 30 days",
                "severity": "major",
                "source": "policy_details"
            })
        elif days_since <= 60:
            score += 15
            evidence.append({
                "indicator": "Claim within 60 days of policy inception",
                "value": f"{days_since} days since inception",
                "benchmark": "Notable threshold: 60 days",
                "severity": "moderate",
                "source": "policy_details"
            })

        # Check days until expiration
        days_until = policy.get("days_until_expiration", 999)
        if days_until <= 60:
            score += 15
            evidence.append({
                "indicator": "Claim near policy expiration",
                "value": f"{days_until} days until expiration",
                "benchmark": "Suspicious threshold: 60 days",
                "severity": "moderate",
                "source": "policy_details"
            })

        # Check Friday loss → Monday report (weekend staging)
        if loss_dt.weekday() == 4 and report_dt.weekday() == 0:
            score += 20
            evidence.append({
                "indicator": "Friday loss, Monday report (weekend staging window)",
                "value": f"Loss {loss_date} (Fri), Report {report_date} (Mon)",
                "benchmark": "Classic staging pattern",
                "severity": "moderate",
                "source": "raw_claim_data"
            })

        # Check recent policy changes within 72 hours of loss
        changes = policy.get("recent_policy_changes", [])
        for change in changes:
            try:
                change_dt = datetime.strptime(change["change_date"], "%Y-%m-%d")
                days_before_loss = (loss_dt - change_dt).days
                if 0 <= days_before_loss <= 3:
                    score += 25
                    evidence.append({
                        "indicator": f"Policy change within 72 hours before loss: {change['change_type']}",
                        "value": f"{change['change_type']} on {change['change_date']} ({days_before_loss} days before loss)",
                        "benchmark": "Critical threshold: 72 hours",
                        "severity": "major",
                        "source": "policy_details"
                    })
                elif 0 <= days_before_loss <= 30:
                    score += 10
                    evidence.append({
                        "indicator": f"Recent policy change before loss: {change['change_type']}",
                        "value": f"{change['change_type']} on {change['change_date']} ({days_before_loss} days before loss)",
                        "benchmark": "Notable if within 30 days",
                        "severity": "moderate",
                        "source": "policy_details"
                    })
            except (ValueError, KeyError):
                pass

        # Check vehicle addition timing
        vehicles = policy.get("vehicles_on_policy", [])
        for v in vehicles:
            try:
                added_dt = datetime.strptime(v["date_added"], "%Y-%m-%d")
                days_before = (loss_dt - added_dt).days
                if 0 <= days_before <= 7:
                    score += 25
                    evidence.append({
                        "indicator": "Vehicle added to policy within 7 days of loss",
                        "value": f"VIN {v['vin']} added {v['date_added']} ({days_before} days before loss)",
                        "benchmark": "Critical: vehicle added just before incident",
                        "severity": "major",
                        "source": "policy_details"
                    })
            except (ValueError, KeyError):
                pass

        # Check lapse/reinstatement pattern
        lapses = policy.get("lapse_history", [])
        for lapse in lapses:
            try:
                reinstate_dt = datetime.strptime(lapse["reinstate_date"], "%Y-%m-%d")
                days_before = (loss_dt - reinstate_dt).days
                if 0 <= days_before <= 30:
                    score += 25
                    evidence.append({
                        "indicator": "Policy reinstated shortly before claim",
                        "value": f"Lapsed {lapse['lapse_date']}, reinstated {lapse['reinstate_date']} ({days_before} days before loss)",
                        "benchmark": "Classic fraud pattern: lapse → reinstate → claim",
                        "severity": "major",
                        "source": "policy_details"
                    })
            except (ValueError, KeyError):
                pass

        score = min(score, 100)

        if score >= 81:
            severity = "critical"
        elif score >= 61:
            severity = "significant"
        elif score >= 41:
            severity = "notable"
        elif score >= 21:
            severity = "minor"
        else:
            severity = "clean"

        return json.dumps({
            "pattern": "suspicious_timing",
            "score": score,
            "severity": severity,
            "evidence": evidence,
            "reasoning": f"Policy {policy_number}: {days_since} days since inception, "
                         f"{len(changes)} recent changes, {len(lapses)} lapse events. Score: {score}/100.",
            "exculpatory_factors": [] if score > 20 else ["Timing appears normal for this claim"]
        })

    except Exception as e:
        logger.error(f"Error in timing analysis for {claim_id}: {e}")
        return json.dumps({
            "pattern": "suspicious_timing", "score": 0, "severity": "clean",
            "evidence": [], "reasoning": f"Analysis error: {e}",
            "exculpatory_factors": ["Analysis could not be completed"]
        })


# ─── Tool 3: Inflated Amounts ───────────────────────────────────────────────

def analyze_inflated_amounts(
    claim_id: str,
    claimed_amount: float,
    vin: str,
    loss_description: str,
    provider_id: str,
) -> str:
    """
    Analyze a claim for inflated amount indicators.

    Compares claimed amounts to vehicle market value and regional repair
    benchmarks. Checks if repair exceeds total loss threshold, if billing
    is disproportionate to damage description, and if the provider has
    elevated billing ratios.

    Args:
        claim_id: The claim identifier
        claimed_amount: Dollar amount claimed
        vin: Vehicle Identification Number for valuation lookup
        loss_description: Free-text loss narrative
        provider_id: Provider identifier for billing ratio check
    """
    try:
        vehicle_data = _load_json("vehicle_valuations.json")
        provider_data = _load_json("provider_network.json")
        vehicle = vehicle_data.get(vin, {})
        provider = provider_data.get(provider_id, {})
        evidence = []
        score = 0

        market_value = vehicle.get("market_value", 0)
        total_loss_threshold = vehicle.get("total_loss_threshold", 0)
        benchmarks = vehicle.get("regional_repair_benchmarks", {})

        # Check if repair exceeds vehicle market value
        if market_value > 0:
            ratio = claimed_amount / market_value
            if ratio > 1.0:
                score += 35
                evidence.append({
                    "indicator": "Repair estimate exceeds vehicle market value",
                    "value": f"${claimed_amount:,.0f} repair vs ${market_value:,.0f} market value ({ratio:.2f}x)",
                    "benchmark": "Total loss threshold: ${:,.0f}".format(total_loss_threshold),
                    "severity": "major",
                    "source": "vehicle_valuation"
                })
            elif ratio > 0.75:
                score += 15
                evidence.append({
                    "indicator": "Repair approaching total loss threshold",
                    "value": f"${claimed_amount:,.0f} repair vs ${market_value:,.0f} market value ({ratio:.2f}x)",
                    "benchmark": "Total loss threshold: ${:,.0f}".format(total_loss_threshold),
                    "severity": "moderate",
                    "source": "vehicle_valuation"
                })

        # Check against regional benchmarks
        desc_lower = loss_description.lower()
        if any(w in desc_lower for w in ["major", "significant", "rear-end", "t-bone", "struck", "collision"]):
            damage_type = "major_collision"
        elif any(w in desc_lower for w in ["windshield", "deer", "hail", "theft", "vandal"]):
            damage_type = "comprehensive"
        else:
            damage_type = "minor_collision"

        bench = benchmarks.get(damage_type, {})
        median = bench.get("median", 0)
        high = bench.get("high", 0)

        if median > 0:
            bench_ratio = claimed_amount / median
            if bench_ratio > 2.0:
                score += 30
                evidence.append({
                    "indicator": f"Claimed amount >{bench_ratio:.1f}x regional median for {damage_type}",
                    "value": f"${claimed_amount:,.0f} vs ${median:,.0f} median",
                    "benchmark": f"Regional range: ${bench.get('low', 0):,.0f}–${high:,.0f}",
                    "severity": "major",
                    "source": "vehicle_valuation"
                })
            elif bench_ratio > 1.5:
                score += 15
                evidence.append({
                    "indicator": f"Claimed amount {bench_ratio:.1f}x regional median for {damage_type}",
                    "value": f"${claimed_amount:,.0f} vs ${median:,.0f} median",
                    "benchmark": f"Regional range: ${bench.get('low', 0):,.0f}–${high:,.0f}",
                    "severity": "moderate",
                    "source": "vehicle_valuation"
                })

        # Check provider billing ratio
        billing_ratio = provider.get("billing_ratio", 1.0)
        if billing_ratio > 2.0:
            score += 20
            evidence.append({
                "indicator": "Provider bills significantly above regional average",
                "value": f"Billing ratio: {billing_ratio:.2f}x regional average",
                "benchmark": "Normal: 0.8–1.2x",
                "severity": "major",
                "source": "provider_network"
            })
        elif billing_ratio > 1.5:
            score += 10
            evidence.append({
                "indicator": "Provider bills above regional average",
                "value": f"Billing ratio: {billing_ratio:.2f}x",
                "benchmark": "Normal: 0.8–1.2x",
                "severity": "moderate",
                "source": "provider_network"
            })

        # Check title history for rebuilt vehicles
        title_history = vehicle.get("title_history", [])
        if "rebuilt" in title_history or "salvage" in title_history:
            score += 10
            evidence.append({
                "indicator": "Vehicle has salvage/rebuilt title history",
                "value": f"Title history: {', '.join(title_history)}",
                "benchmark": "Clean title expected",
                "severity": "moderate",
                "source": "vehicle_valuation"
            })

        score = min(score, 100)

        if score >= 81:
            severity = "critical"
        elif score >= 61:
            severity = "significant"
        elif score >= 41:
            severity = "notable"
        elif score >= 21:
            severity = "minor"
        else:
            severity = "clean"

        return json.dumps({
            "pattern": "inflated_amounts",
            "score": score,
            "severity": severity,
            "evidence": evidence,
            "reasoning": f"Claimed ${claimed_amount:,.0f} on vehicle worth ${market_value:,.0f}. "
                         f"Provider billing ratio: {billing_ratio:.2f}x. Score: {score}/100.",
            "exculpatory_factors": [] if score > 20 else ["Claimed amounts within normal parameters"]
        })

    except Exception as e:
        logger.error(f"Error in inflated amounts analysis for {claim_id}: {e}")
        return json.dumps({
            "pattern": "inflated_amounts", "score": 0, "severity": "clean",
            "evidence": [], "reasoning": f"Analysis error: {e}",
            "exculpatory_factors": ["Analysis could not be completed"]
        })


# ─── Tool 4: Provider Network Anomalies ─────────────────────────────────────

def analyze_provider_network(
    claim_id: str,
    provider_id: str,
    provider_name: str,
) -> str:
    """
    Analyze providers in this claim for fraud ring indicators.

    Checks for: billing ratio above regional average, license status
    issues, circular referral patterns, high claim volume, geographic
    anomalies, and prior flagged claims.

    Args:
        claim_id: The claim identifier
        provider_id: The provider identifier (e.g., "PRV-0093")
        provider_name: Name of the provider
    """
    try:
        provider_data = _load_json("provider_network.json")
        provider = provider_data.get(provider_id, {})
        evidence = []
        score = 0

        if not provider:
            return json.dumps({
                "pattern": "provider_network", "score": 5, "severity": "clean",
                "evidence": [], "reasoning": f"Provider {provider_id} not found in database.",
                "exculpatory_factors": ["Provider not in network database — limited analysis"]
            })

        billing_ratio = provider.get("billing_ratio", 1.0)
        license_status = provider.get("license_status", "active")
        referrals = provider.get("referral_connections", [])
        claims_outside = provider.get("claims_outside_service_area", 0)
        flagged_count = provider.get("flagged_claims_count", 0)
        total_claims = provider.get("total_claims_served", 0)

        # Check billing ratio
        if billing_ratio > 2.0:
            score += 25
            avg_billing = provider.get("average_billing_amount", 0)
            regional_avg = provider.get("regional_average_billing", 0)
            evidence.append({
                "indicator": "Provider billing significantly above regional average",
                "value": f"{billing_ratio:.2f}x regional average (${avg_billing:,.0f} vs ${regional_avg:,.0f})",
                "benchmark": "Normal: 0.8–1.2x regional average",
                "severity": "major",
                "source": "provider_network"
            })
        elif billing_ratio > 1.5:
            score += 10
            evidence.append({
                "indicator": "Provider billing above regional average",
                "value": f"{billing_ratio:.2f}x regional average",
                "benchmark": "Normal: 0.8–1.2x",
                "severity": "moderate",
                "source": "provider_network"
            })

        # Check license status
        if license_status == "under_investigation":
            score += 30
            evidence.append({
                "indicator": "Provider under regulatory investigation",
                "value": f"License status: {license_status}",
                "benchmark": "Expected: active",
                "severity": "major",
                "source": "provider_network"
            })
        elif license_status in ("expired", "suspended"):
            score += 25
            evidence.append({
                "indicator": f"Provider license {license_status}",
                "value": f"License status: {license_status}",
                "benchmark": "Expected: active",
                "severity": "major",
                "source": "provider_network"
            })

        # Check referral connections (ring detection)
        if len(referrals) >= 2:
            high_shared = [r for r in referrals if r.get("shared_claims", 0) >= 10]
            if len(high_shared) >= 2:
                score += 25
                ref_names = [r["provider_name"] for r in high_shared[:3]]
                evidence.append({
                    "indicator": "Circular referral pattern detected (potential fraud ring)",
                    "value": f"Strong connections to: {', '.join(ref_names)}",
                    "benchmark": "Normal: 0-1 referral connections",
                    "severity": "major",
                    "source": "provider_network"
                })
            elif referrals:
                score += 10
                evidence.append({
                    "indicator": "Provider has referral network connections",
                    "value": f"{len(referrals)} connected providers",
                    "benchmark": "Normal: 0-1 connections",
                    "severity": "moderate",
                    "source": "provider_network"
                })

        # Check geographic anomalies
        if claims_outside > 3:
            score += 10
            evidence.append({
                "indicator": "Provider serving claims outside normal service area",
                "value": f"{claims_outside} claims outside service area",
                "benchmark": "Normal: 0-2",
                "severity": "moderate",
                "source": "provider_network"
            })

        # Check prior flagged claims
        if flagged_count > 2:
            score += 15
            evidence.append({
                "indicator": "Provider has multiple previously flagged claims",
                "value": f"{flagged_count} prior flagged claims",
                "benchmark": "Normal: 0",
                "severity": "moderate",
                "source": "provider_network"
            })
        elif flagged_count > 0:
            score += 5
            evidence.append({
                "indicator": "Provider has prior flagged claims",
                "value": f"{flagged_count} prior flagged claim(s)",
                "benchmark": "Normal: 0",
                "severity": "minor",
                "source": "provider_network"
            })

        score = min(score, 100)

        if score >= 81:
            severity = "critical"
        elif score >= 61:
            severity = "significant"
        elif score >= 41:
            severity = "notable"
        elif score >= 21:
            severity = "minor"
        else:
            severity = "clean"

        return json.dumps({
            "pattern": "provider_network",
            "score": score,
            "severity": severity,
            "evidence": evidence,
            "reasoning": f"Provider {provider_name} ({provider_id}): billing {billing_ratio:.2f}x, "
                         f"license: {license_status}, {len(referrals)} referral connections, "
                         f"{flagged_count} flagged claims. Score: {score}/100.",
            "exculpatory_factors": [] if score > 20 else ["Provider profile appears clean"]
        })

    except Exception as e:
        logger.error(f"Error in provider analysis for {claim_id}: {e}")
        return json.dumps({
            "pattern": "provider_network", "score": 0, "severity": "clean",
            "evidence": [], "reasoning": f"Analysis error: {e}",
            "exculpatory_factors": ["Analysis could not be completed"]
        })


# ─── Tool 5: Composite Score Calculator ─────────────────────────────────────

def compute_fraud_composite_score(
    claim_id: str,
    duplicate_score: int,
    timing_score: int,
    inflated_score: int,
    provider_score: int,
) -> str:
    """
    Calculate the weighted composite fraud score from 4 pattern sub-scores.

    Weights: Duplicate/Similar 30%, Suspicious Timing 20%,
    Inflated Amounts 25%, Provider Network 25%.
    Also determines confidence level and priority tier.

    Args:
        claim_id: The claim identifier
        duplicate_score: Score from duplicate/similar analysis (0-100)
        timing_score: Score from suspicious timing analysis (0-100)
        inflated_score: Score from inflated amounts analysis (0-100)
        provider_score: Score from provider network analysis (0-100)
    """
    composite = (
        duplicate_score * 0.30
        + timing_score * 0.20
        + inflated_score * 0.25
        + provider_score * 0.25
    )
    composite = round(composite, 1)

    flagged = sum(1 for s in [duplicate_score, timing_score, inflated_score, provider_score] if s > 40)

    if flagged >= 3:
        confidence = "high"
    elif flagged == 2:
        confidence = "medium"
    else:
        confidence = "low"

    if composite >= 80:
        tier = "critical"
    elif composite >= 60:
        tier = "high"
    elif composite >= 40:
        tier = "medium"
    else:
        tier = "low"

    return json.dumps({
        "claim_id": claim_id,
        "composite_score": composite,
        "confidence": confidence,
        "priority_tier": tier,
        "patterns_flagged": flagged,
        "pattern_scores": {
            "duplicate_similar": duplicate_score,
            "suspicious_timing": timing_score,
            "inflated_amounts": inflated_score,
            "provider_network": provider_score,
        },
        "weights": {
            "duplicate_similar": 0.30,
            "suspicious_timing": 0.20,
            "inflated_amounts": 0.25,
            "provider_network": 0.25,
        }
    })
