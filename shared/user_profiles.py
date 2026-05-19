"""
User Profiling for the SIU Investigator Chat Interface.

Defines two SIU investigator personas (Kevin and Diana) and provides
logic to detect which persona a query matches, then format response
instructions accordingly.

Kevin Torres (Junior) → Detailed explanations, term definitions, walkthroughs
Diana Okafor (Senior) → Concise tables, statistical summaries, confidence flags
"""

from typing import Optional


# ─── SIU Investigator Profiles ───────────────────────────────────────────────

PROFILES: dict[str, dict] = {

    "kevin": {
        "name": "Kevin Torres",
        "role": "Junior SIU Analyst",
        "experience_level": "junior",
        "experience_years": 2,
        "detail_preference": "detailed",
        "response_style": "educational",
        "description": (
            "Kevin is a junior analyst with 2 years of SIU experience. "
            "He understands basic insurance concepts but needs help interpreting "
            "complex fraud patterns and knowing what to investigate next."
        ),
    },

    "diana": {
        "name": "Diana Okafor",
        "role": "Senior SIU Lead",
        "experience_level": "senior",
        "experience_years": 14,
        "detail_preference": "concise",
        "response_style": "statistical",
        "description": (
            "Diana is a senior SIU lead with 14 years of fraud investigation "
            "experience. She needs rapid access to data, patterns, and scores. "
            "She does not need terms explained."
        ),
    },
}


# ─── Response Formatting Templates ──────────────────────────────────────────

FORMATTING_GUIDANCE: dict[str, str] = {

    "junior": (
        "FORMAT FOR JUNIOR ANALYST:\n"
        "- Use clear, structured headings for each section\n"
        "- Define technical terms in parentheses the first time they appear\n"
        "  Example: 'billing ratio (how much this provider charges vs the regional average)'\n"
        "- For each fraud indicator, explain:\n"
        "  1. WHAT was found (the data point)\n"
        "  2. WHY it matters (what it indicates about fraud)\n"
        "  3. WHAT TO DO next (specific investigative action)\n"
        "- Use bullet points and numbered lists for clarity\n"
        "- Include a 'Key Takeaway' summary at the end\n"
        "- When showing scores, explain the tier system:\n"
        "  🔴 Critical (80-100): Immediate investigation needed\n"
        "  🟠 High (60-79): Investigation recommended\n"
        "  🟡 Medium (40-59): Enhanced monitoring\n"
        "  🟢 Low (0-39): No immediate action\n"
        "- If the user asks about a specific pattern, walk through the\n"
        "  evidence step by step like a mentor explaining to a trainee\n"
    ),

    "senior": (
        "FORMAT FOR SENIOR ANALYST:\n"
        "- Be concise. No definitions or explanations of standard terms.\n"
        "- Lead with the key metric or finding.\n"
        "- Use tables for comparative data:\n"
        "  | Claim ID | Score | Tier | Top Pattern | Amount |\n"
        "- Use inline confidence tags: [HIGH_CONF], [MED_CONF], [LOW_CONF]\n"
        "- Prioritize actionable data: provider names, dollar amounts, dates\n"
        "- Group by pattern or tier when showing multiple claims\n"
        "- Skip walkthroughs. Present evidence directly:\n"
        "  'PRV-0093: billing 2.83x regional avg, 18 shared claims with PRV-0188'\n"
        "- For drill-downs, show the data in a compact evidence table\n"
        "- End with a 1-line recommendation, not a paragraph\n"
    ),
}


# ─── Public API ──────────────────────────────────────────────────────────────

def get_profile(name: str) -> dict:
    """
    Get a user profile by name (case-insensitive).

    Args:
        name: Profile identifier — "kevin" or "diana"

    Returns:
        Profile dict with all persona attributes

    Raises:
        KeyError: If profile name not found
    """
    name_lower = name.lower()
    if name_lower not in PROFILES:
        raise KeyError(
            f"Unknown profile '{name}'. Available: {list(PROFILES.keys())}"
        )
    return PROFILES[name_lower]


def get_all_profiles() -> dict[str, dict]:
    """Return all available user profiles."""
    return PROFILES.copy()


def format_response_instruction(profile: dict) -> str:
    """
    Generate formatting guidance for the LLM based on user profile.

    This string is injected into the orchestrator's query response prompt
    so the LLM adapts its output style to match the user's experience level.

    Args:
        profile: User profile dict (from get_profile)

    Returns:
        Formatting instruction string
    """
    experience = profile.get("experience_level", "junior")
    return FORMATTING_GUIDANCE.get(experience, FORMATTING_GUIDANCE["junior"])


def detect_user_from_query(query: str) -> Optional[dict]:
    """
    Attempt to detect which user profile matches based on explicit
    name mentions in the query.

    This is a simple heuristic check — the Few-Shot LLM classifier
    in prompt_manager.py handles ambiguous cases.

    Args:
        query: The user's query text

    Returns:
        Matching profile dict, or None if no explicit match found
    """
    query_lower = query.lower()

    # Check for explicit name mentions
    for profile_key, profile_data in PROFILES.items():
        name_parts = profile_data["name"].lower().split()
        if any(part in query_lower for part in name_parts):
            return profile_data

    # Check for explicit role mentions
    if any(term in query_lower for term in ["junior", "trainee", "new analyst"]):
        return PROFILES["kevin"]
    if any(term in query_lower for term in ["senior", "lead", "supervisor"]):
        return PROFILES["diana"]

    return None


def get_profile_for_session(
    user_id: Optional[str] = None,
    query: Optional[str] = None,
) -> dict:
    """
    Resolve the user profile for a session, using these fallback rules:

    1. If user_id matches a known profile name → use that profile
    2. If query text mentions a known name/role → use that profile
    3. Default → Kevin (junior) for the safest, most detailed responses

    Args:
        user_id: Optional explicit user identifier
        query: Optional query text for heuristic detection

    Returns:
        Resolved profile dict
    """
    # Priority 1: Explicit user_id
    if user_id:
        user_lower = user_id.lower()
        if user_lower in PROFILES:
            return PROFILES[user_lower]
        # Check partial name match
        for key, profile in PROFILES.items():
            if user_lower in profile["name"].lower():
                return profile

    # Priority 2: Query-based detection
    if query:
        detected = detect_user_from_query(query)
        if detected:
            return detected

    # Priority 3: Default to Kevin (junior) — safest fallback
    # (over-explaining is better than under-explaining)
    return PROFILES["kevin"]
