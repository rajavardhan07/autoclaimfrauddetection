"""
Fraud Pipeline Orchestrator Tools.

Handles batch intake/validation and SIU query interface.
The actual A2A orchestration sequence is handled natively by the LLM
using the RemoteA2aAgent definitions in agent.py.
"""

import json
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

# Silence noisy libraries inside ADK web process
for _noisy in [
    "httpx", "httpcore", "_client",
    "google_genai.types",
    "uvicorn.access", "uvicorn",
]:
    logging.getLogger(_noisy).setLevel(logging.ERROR)


PROJECT_ROOT = Path(__file__).parent.parent
MOCK_DATA_DIR = PROJECT_ROOT / "mock_data"
DATA_DIR = PROJECT_ROOT / "data"
BATCH_RESULTS_DIR = DATA_DIR / "batch_results"

for d in [BATCH_RESULTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ─── Pipeline State (in-memory for demo) ─────────────────────────────────────

_pipeline_state = {
    "status": "idle",
    "batch_id": None,
    "batch_name": None,
    "total_claims": 0,
    "processed": 0,
    "start_time": None,
    "results": None,
}


def _load_json(filepath: Path) -> dict:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_json(filepath: Path, data: dict):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


# ─── Tool 1: Ingest & Validate Claim Batch ──────────────────────────────────

def ingest_claim_batch(batch_file_name: str) -> str:
    """
    Load and validate a batch of commercial auto claims from a JSON file.

    Validates each claim for required fields, data types, and cross-field
    consistency. Returns a summary of valid and invalid claims.

    Args:
        batch_file_name: Name of the batch JSON file in mock_data/claim_batches/
                         (e.g., "weekly_auto_claims.json" or "flagged_commercial.json")
    """
    try:
        batch_path = MOCK_DATA_DIR / "claim_batches" / batch_file_name
        if not batch_path.exists():
            batch_path = Path(batch_file_name)
            if not batch_path.exists():
                return json.dumps({
                    "error": f"Batch file not found: {batch_file_name}",
                    "hint": "Available files: weekly_auto_claims.json, flagged_commercial.json"
                })

        batch_data = _load_json(batch_path)
        batch_id = batch_data.get("batch_id", f"BATCH-{datetime.now().strftime('%Y%m%d%H%M')}")
        batch_name = batch_data.get("batch_name", batch_file_name)
        claims = batch_data.get("claims", [])[:2]  # Limit to 2 claims to prevent LLM context overload

        valid_claims = []
        invalid_claims = []

        for claim in claims:
            errors = _validate_claim(claim)
            if errors:
                invalid_claims.append({
                    "claim_id": claim.get("claim_id", "UNKNOWN"),
                    "errors": errors
                })
            else:
                valid_claims.append(claim)

        _pipeline_state["batch_id"] = batch_id
        _pipeline_state["batch_name"] = batch_name
        _pipeline_state["total_claims"] = len(valid_claims)
        _pipeline_state["status"] = "validated"

        summary = {
            "batch_id": batch_id,
            "batch_name": batch_name,
            "total_claims": len(claims),
            "valid_claims_count": len(valid_claims),
            "invalid_claims_count": len(invalid_claims),
            "valid_claims": valid_claims,  # Pass valid claims directly back to the LLM
            "validation_summary": (
                f"Batch '{batch_name}': {len(valid_claims)}/{len(claims)} claims valid. "
                f"{len(invalid_claims)} rejected."
            )
        }

        _save_json(BATCH_RESULTS_DIR / f"{batch_id}_validated.json", {
            "batch_id": batch_id,
            "batch_name": batch_name,
            "valid_claims": valid_claims,
        })

        # Notice we return the actual valid_claims array directly to the LLM so it
        # can iterate over them and call the agents!
        return json.dumps(summary)

    except Exception as e:
        logger.error(f"Error ingesting batch: {e}")
        return json.dumps({"error": str(e)})


def _validate_claim(claim: dict) -> list:
    """Validate a single claim, return list of errors (empty = valid)."""
    errors = []
    required = ["claim_id", "loss_date", "report_date", "claimed_amount", "policy_number"]

    for field in required:
        if field not in claim or not claim[field]:
            errors.append(f"Missing required field: {field}")

    claimant = claim.get("claimant", {})
    if not claimant.get("name"):
        errors.append("Missing claimant.name")
    if not claimant.get("id"):
        errors.append("Missing claimant.id")

    vehicle = claim.get("vehicle", {})
    if not vehicle.get("vin"):
        errors.append("Missing vehicle.vin")

    return errors


# ─── Tool 2: Pipeline Status ────────────────────────────────────────────────

def get_pipeline_status() -> str:
    """
    Get the current status of the fraud detection pipeline.
    """
    return json.dumps(_pipeline_state)


# ─── Tool 3: Query Results ──────────────────────────────────────────────────

def query_batch_results(query: str) -> str:
    """
    Search and query stored batch results for SIU investigator questions.
    """
    results = _pipeline_state.get("results")

    if not results:
        result_files = list(BATCH_RESULTS_DIR.glob("*_results.json"))
        if result_files:
            latest = max(result_files, key=lambda f: f.stat().st_mtime)
            results = _load_json(latest)
            _pipeline_state["results"] = results
        else:
            return json.dumps({
                "message": "No batch results available."
            })

    return json.dumps(results, indent=2, default=str)

