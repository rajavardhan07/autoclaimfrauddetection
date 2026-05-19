"""
Enrichment Agent Tools — 4 mock API lookup functions.

Each tool reads from a mock JSON database and returns structured data.
The Enrichment Agent's LLM calls these tools using the ReAct pattern
(Thought -> Action -> Observation) to gather all contextual data
for a raw claim.

These are registered as ADK function tools — the LLM decides when
to call them based on the system instruction.
"""

import json
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# ─── Data Directory ──────────────────────────────────────────────────────────
# Resolve project root relative to this file's location
# This file is at: AutoFraudDetection/claim_data_enrichment/tools.py
# Project root is: AutoFraudDetection/
PROJECT_ROOT = Path(__file__).parent.parent
MOCK_DATA_DIR = PROJECT_ROOT / "mock_data"


def _load_json(filename: str) -> dict:
    """
    Load a mock data JSON file from the mock_data directory.

    Args:
        filename: Name of the JSON file (e.g., "claimant_histories.json")

    Returns:
        Parsed JSON as a Python dict

    Raises:
        FileNotFoundError: If the mock data file doesn't exist
    """
    filepath = MOCK_DATA_DIR / filename
    if not filepath.exists():
        raise FileNotFoundError(
            f"Mock data file not found: {filepath}. "
            f"Ensure mock_data/{filename} exists in the project root."
        )
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


# ─── Tool 1: Claimant History Lookup ─────────────────────────────────────────

def lookup_claimant_history(claimant_id: str) -> str:
    """
    Look up a claimant's prior claims history, fraud flags, and associated records.

    This simulates querying the insurer's claims management system and
    industry databases like ISO ClaimSearch. Returns the claimant's full
    history including prior claims, fraud flags, claim frequency, and
    total prior payouts.

    Args:
        claimant_id: The unique claimant identifier (e.g., "C-4821")

    Returns:
        JSON string containing the claimant's history, or an error message
        if the claimant is not found in the database.
    """
    try:
        data = _load_json("claimant_histories.json")
        result = data.get(claimant_id)

        if result is None:
            return json.dumps({
                "status": "not_found",
                "claimant_id": claimant_id,
                "message": (
                    f"No prior history found for claimant {claimant_id}. "
                    "This could be a first-time claimant with no prior records."
                ),
                "total_prior_claims": 0,
                "prior_fraud_flags": 0,
            })

        return json.dumps({
            "status": "found",
            **result,
        })

    except Exception as e:
        logger.error(f"Error looking up claimant {claimant_id}: {e}")
        return json.dumps({
            "status": "error",
            "claimant_id": claimant_id,
            "message": f"Failed to retrieve claimant history: {str(e)}",
        })


# ─── Tool 2: Provider Network Lookup ────────────────────────────────────────

def lookup_provider_network(provider_id: str) -> str:
    """
    Look up a service provider's billing patterns, license status, and referral network.

    This simulates querying provider licensing databases and the insurer's
    internal billing analytics. Returns billing ratios, referral connections
    (for fraud ring detection), license status, and flagged claims count.

    Args:
        provider_id: The unique provider identifier (e.g., "PRV-0093")

    Returns:
        JSON string containing the provider's network data, or an error
        message if the provider is not found.
    """
    try:
        data = _load_json("provider_network.json")
        result = data.get(provider_id)

        if result is None:
            return json.dumps({
                "status": "not_found",
                "provider_id": provider_id,
                "message": (
                    f"No records found for provider {provider_id}. "
                    "Provider may be new or not in our network database."
                ),
                "billing_ratio": 1.0,
                "referral_connections": [],
                "flagged_claims_count": 0,
            })

        return json.dumps({
            "status": "found",
            **result,
        })

    except Exception as e:
        logger.error(f"Error looking up provider {provider_id}: {e}")
        return json.dumps({
            "status": "error",
            "provider_id": provider_id,
            "message": f"Failed to retrieve provider data: {str(e)}",
        })


# ─── Tool 3: Vehicle Valuation Lookup ────────────────────────────────────────

def lookup_vehicle_valuation(vin: str) -> str:
    """
    Look up a vehicle's market value, repair cost benchmarks, and claim history.

    This simulates querying vehicle valuation services like Kelley Blue Book,
    NADA Guides, or CCC ONE. Returns the vehicle's current market value,
    salvage value, total loss threshold, regional repair cost benchmarks,
    prior claims filed on the same VIN, and title history.

    Args:
        vin: The Vehicle Identification Number (e.g., "1FTFW1E53NFA12345")

    Returns:
        JSON string containing the vehicle's valuation data, or an error
        message if the VIN is not found.
    """
    try:
        data = _load_json("vehicle_valuations.json")
        result = data.get(vin)

        if result is None:
            return json.dumps({
                "status": "not_found",
                "vin": vin,
                "message": (
                    f"No valuation data found for VIN {vin}. "
                    "Vehicle may be too new or not in valuation databases."
                ),
                "market_value": None,
                "prior_claims_on_vin": [],
                "title_history": ["unknown"],
            })

        return json.dumps({
            "status": "found",
            **result,
        })

    except Exception as e:
        logger.error(f"Error looking up vehicle {vin}: {e}")
        return json.dumps({
            "status": "error",
            "vin": vin,
            "message": f"Failed to retrieve vehicle valuation: {str(e)}",
        })


# ─── Tool 4: Policy Details Lookup ──────────────────────────────────────────

def lookup_policy_details(policy_number: str) -> str:
    """
    Look up an insurance policy's details, recent changes, and coverage history.

    This simulates querying the insurer's Policy Administration System.
    Returns policy inception/expiration dates, coverage limits, recent
    policy changes (vehicle additions, coverage increases), premium
    payment history, and any lapse/reinstatement records.

    Args:
        policy_number: The policy identifier (e.g., "POL-COMM-88214")

    Returns:
        JSON string containing the policy details, or an error message
        if the policy is not found.
    """
    try:
        data = _load_json("policy_details.json")
        result = data.get(policy_number)

        if result is None:
            return json.dumps({
                "status": "not_found",
                "policy_number": policy_number,
                "message": (
                    f"No policy found for {policy_number}. "
                    "Policy may be from a different carrier or expired."
                ),
                "policy_status": "unknown",
                "recent_policy_changes": [],
                "lapse_history": [],
            })

        return json.dumps({
            "status": "found",
            **result,
        })

    except Exception as e:
        logger.error(f"Error looking up policy {policy_number}: {e}")
        return json.dumps({
            "status": "error",
            "policy_number": policy_number,
            "message": f"Failed to retrieve policy details: {str(e)}",
        })
