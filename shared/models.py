"""
Shared data models for the Auto Fraud Detection pipeline.

Defines typed dataclasses used across all agents to ensure consistent
data contracts. Every agent imports these instead of defining its own structures.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


# ─── Enums ───────────────────────────────────────────────────────────────────

class PriorityTier(str, Enum):
    """Fraud score priority classification."""
    CRITICAL = "critical"   # 80-100: Immediate SIU investigation
    HIGH = "high"           # 60-79:  SIU investigation recommended
    MEDIUM = "medium"       # 40-59:  Enhanced monitoring
    LOW = "low"             # 0-39:   No immediate action


class ConfidenceLevel(str, Enum):
    """Confidence in the fraud assessment based on evidence density."""
    HIGH = "high"       # 3+ patterns flagged with evidence
    MEDIUM = "medium"   # 2 patterns flagged
    LOW = "low"         # 1 pattern flagged or weak evidence


class LicenseStatus(str, Enum):
    """Provider license status."""
    ACTIVE = "active"
    EXPIRED = "expired"
    SUSPENDED = "suspended"
    UNDER_INVESTIGATION = "under_investigation"


class PolicyStatus(str, Enum):
    """Insurance policy status."""
    ACTIVE = "active"
    LAPSED = "lapsed"
    CANCELLED = "cancelled"
    REINSTATED = "reinstated"


class EnrichmentStatus(str, Enum):
    """Status of the enrichment process for a claim."""
    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"


# ─── Claim Data Models ──────────────────────────────────────────────────────

@dataclass
class Claimant:
    """Person or entity filing the insurance claim."""
    name: str
    id: str
    phone: str = ""
    email: str = ""
    address: str = ""


@dataclass
class Vehicle:
    """Vehicle involved in the claim."""
    vin: str
    year: int
    make: str
    model: str
    mileage: int = 0


@dataclass
class Provider:
    """Service provider handling the claim (repair shop, medical, attorney)."""
    id: str
    name: str
    type: str   # repair_shop, medical, attorney, towing


@dataclass
class Claim:
    """A single commercial auto insurance claim — the core data unit."""
    claim_id: str
    claimant: dict          # Raw claimant dict from JSON
    loss_date: str          # ISO 8601 date
    report_date: str        # ISO 8601 date
    loss_description: str
    claimed_amount: float
    vehicle: dict           # Raw vehicle dict from JSON
    provider: dict          # Raw provider dict from JSON
    policy_number: str
    coverage_type: str


@dataclass
class ClaimBatch:
    """A batch of claims submitted for fraud analysis."""
    batch_id: str
    batch_name: str
    submission_date: str
    submitted_by: str
    total_claims: int
    valid_claims: list       # List of validated Claim dicts
    invalid_claims: list     # List of {claim_id, errors} dicts
    validation_summary: str


# ─── Enrichment Data Models ─────────────────────────────────────────────────

@dataclass
class PriorClaim:
    """A prior claim from the claimant's history."""
    claim_id: str
    loss_date: str
    loss_type: str
    claimed_amount: float
    outcome: str
    fraud_flag: bool
    loss_description: str = ""


@dataclass
class ClaimantHistory:
    """Enrichment data: claimant's prior claims and associated records."""
    claimant_id: str
    claimant_name: str
    total_prior_claims: int
    prior_claims: list          # List of PriorClaim dicts
    known_addresses: list       # List of address strings
    associated_vehicles: list   # List of vehicle dicts
    associated_policies: list   # List of policy number strings
    prior_fraud_flags: int
    claim_frequency_per_year: float
    total_prior_payouts: float


@dataclass
class ProviderNetwork:
    """Enrichment data: provider billing patterns and network connections."""
    provider_id: str
    provider_name: str
    provider_type: str
    license_status: str
    total_claims_served: int
    average_billing_amount: float
    regional_average_billing: float
    billing_ratio: float
    referral_connections: list   # List of {provider_id, provider_name, shared_claims}
    geographic_service_area: str
    claims_outside_service_area: int
    flagged_claims_count: int


@dataclass
class VehicleValuation:
    """Enrichment data: vehicle market value and repair benchmarks."""
    vin: str
    year: int
    make: str
    model: str
    market_value: float
    salvage_value: float
    total_loss_threshold: float
    regional_repair_benchmarks: dict    # {minor_collision, major_collision, comprehensive}
    prior_claims_on_vin: list           # List of {claim_id, date, amount}
    title_history: list                 # List of strings: clean, salvage, rebuilt


@dataclass
class PolicyDetails:
    """Enrichment data: policy information and recent changes."""
    policy_number: str
    inception_date: str
    expiration_date: str
    days_since_inception: int
    days_until_expiration: int
    coverage_type: str
    coverage_limits: dict
    premium_amount: float
    premium_payment_history: list
    recent_policy_changes: list     # List of {change_date, change_type, details}
    vehicles_on_policy: list        # List of {vin, date_added}
    policy_status: str
    lapse_history: list             # List of {lapse_date, reinstate_date}


@dataclass
class EnrichedClaim:
    """A claim enriched with all contextual data, ready for fraud analysis."""
    claim_id: str
    raw_claim: dict
    claimant_history: dict
    provider_network: dict
    vehicle_valuation: dict
    policy_details: dict
    enrichment_status: str
    enrichment_timestamp: str = ""


# ─── Fraud Analysis Data Models ─────────────────────────────────────────────

@dataclass
class EvidenceItem:
    """A single piece of evidence supporting a fraud flag."""
    indicator: str      # What was found
    value: str          # Specific data value
    benchmark: str      # What the normal/expected value is
    severity: str       # minor, moderate, major
    source: str         # Which data source provided this


@dataclass
class PatternResult:
    """Result from a single fraud pattern analysis."""
    pattern: str        # duplicate_similar, suspicious_timing, etc.
    score: float        # 0-100
    severity: str       # clean, minor, notable, significant, critical
    evidence: list      # List of EvidenceItem dicts
    reasoning: str      # CoT reasoning summary
    exculpatory_factors: list = field(default_factory=list)  # Factors that reduce suspicion


@dataclass
class FraudAnalysis:
    """Complete fraud analysis for a single claim across all patterns."""
    claim_id: str
    pattern_results: dict   # {pattern_name: PatternResult dict}
    composite_score: float
    confidence: str         # high, medium, low
    priority_tier: str      # critical, high, medium, low
    patterns_flagged: int   # Count of patterns with score > 40


@dataclass
class InvestigationReport:
    """Generated investigation report for a flagged claim."""
    claim_id: str
    report_content: str     # Full Markdown report
    priority_score: float
    priority_rank: str      # P1-Immediate, P2-Urgent, P3-Standard, P4-Monitor
    estimated_exposure: float
    generated_timestamp: str = ""


# ─── Batch Results ───────────────────────────────────────────────────────────

@dataclass
class ClaimResult:
    """Complete processing result for a single claim in the batch."""
    claim_id: str
    claimant_name: str
    claimed_amount: float
    enrichment: dict            # EnrichedClaim data
    fraud_analysis: dict        # FraudAnalysis data
    investigation_report: Optional[str] = None   # Markdown report (only if score >= 40)


@dataclass
class BatchSummary:
    """Summary of a fully processed batch of claims."""
    batch_id: str
    batch_name: str
    total_claims: int
    claims_analyzed: int
    tier_distribution: dict     # {critical: N, high: N, medium: N, low: N}
    results: list               # List of ClaimResult dicts, sorted by score desc
    top_patterns: list          # Most frequently triggered patterns
    provider_frequency: dict    # Providers appearing on multiple claims
    processing_time_seconds: float = 0.0


# ─── Utility Functions ───────────────────────────────────────────────────────

def classify_tier(score: float) -> str:
    """Classify a composite fraud score into a priority tier."""
    if score >= 80:
        return PriorityTier.CRITICAL.value
    elif score >= 60:
        return PriorityTier.HIGH.value
    elif score >= 40:
        return PriorityTier.MEDIUM.value
    else:
        return PriorityTier.LOW.value


def classify_confidence(patterns_flagged: int) -> str:
    """Classify confidence level based on how many patterns flagged (score > 40)."""
    if patterns_flagged >= 3:
        return ConfidenceLevel.HIGH.value
    elif patterns_flagged == 2:
        return ConfidenceLevel.MEDIUM.value
    else:
        return ConfidenceLevel.LOW.value


def compute_composite_score(pattern_scores: dict) -> float:
    """
    Compute weighted composite fraud score from individual pattern scores.

    Weights (MVP - 4 patterns):
        - duplicate_similar: 30%
        - suspicious_timing: 20%
        - inflated_amounts:  25%
        - provider_network:  25%
    """
    weights = {
        "duplicate_similar": 0.30,
        "suspicious_timing": 0.20,
        "inflated_amounts": 0.25,
        "provider_network": 0.25,
    }
    total = sum(
        pattern_scores.get(pattern, 0) * weight
        for pattern, weight in weights.items()
    )
    return round(total, 1)
