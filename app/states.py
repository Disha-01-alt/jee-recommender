"""Canonical list of Indian States/UTs and an institute -> state resolver.

NITs and GFTIs allocate seats via Home-State (HS) and Other-State (OS) quotas,
so we must know each institute's state to decide which quota a candidate is
eligible for. The resolver works in three passes:

  1. explicit state name found in the institute string,
  2. a known city/keyword -> state lookup,
  3. fall back to ``None`` (treated as a national/AI-style seat open to all).

IITs admit purely on the All-India (AI) quota, so their state is irrelevant for
eligibility and we don't need to resolve it.
"""
from __future__ import annotations

# Official States + Union Territories that field candidates (used to populate
# the "Home State" dropdown in the portal).
INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
    "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
]

# Common spellings / aliases people may select -> canonical state.
STATE_ALIASES = {
    "j&k": "Jammu and Kashmir",
    "jammu & kashmir": "Jammu and Kashmir",
    "jammu and kashmir": "Jammu and Kashmir",
    "pondicherry": "Puducherry",
    "orissa": "Odisha",
    "uttaranchal": "Uttarakhand",
    "gujrat": "Gujarat",
    "nct of delhi": "Delhi",
    "new delhi": "Delhi",
}

# City / keyword -> state for institutes that don't name their state directly.
CITY_STATE = {
    "jaipur": "Rajasthan", "ajmer": "Rajasthan", "kota": "Rajasthan",
    "bhopal": "Madhya Pradesh", "indore": "Madhya Pradesh", "jabalpur": "Madhya Pradesh",
    "gwalior": "Madhya Pradesh", "sagar": "Madhya Pradesh",
    "allahabad": "Uttar Pradesh", "prayagraj": "Uttar Pradesh", "lucknow": "Uttar Pradesh",
    "varanasi": "Uttar Pradesh", "gorakhpur": "Uttar Pradesh", "amethi": "Uttar Pradesh",
    "fursatganj": "Uttar Pradesh",
    "surat": "Gujarat", "vadodara": "Gujarat", "ahmedabad": "Gujarat",
    "gandhinagar": "Gujarat", "diu": "Dadra and Nagar Haveli and Daman and Diu",
    "nagpur": "Maharashtra", "mumbai": "Maharashtra", "pune": "Maharashtra",
    "aurangabad": "Maharashtra",
    "warangal": "Telangana", "hyderabad": "Telangana",
    "calicut": "Kerala", "kozhikode": "Kerala", "kottayam": "Kerala",
    "surathkal": "Karnataka", "mangalore": "Karnataka", "dharwad": "Karnataka",
    "raichur": "Karnataka", "bengaluru": "Karnataka", "bangalore": "Karnataka",
    "rourkela": "Odisha", "bhubaneswar": "Odisha", "raipur": "Chhattisgarh",
    "bhilai": "Chhattisgarh", "bilaspur": "Chhattisgarh", "naya raipur": "Chhattisgarh",
    "durgapur": "West Bengal", "kalyani": "West Bengal", "shibpur": "West Bengal",
    "malda": "West Bengal",
    "hamirpur": "Himachal Pradesh", "una": "Himachal Pradesh",
    "kurukshetra": "Haryana", "sonepat": "Haryana", "kilohrad": "Haryana", "kundli": "Haryana",
    "jalandhar": "Punjab", "longowal": "Punjab", "ropar": "Punjab", "chandigarh": "Chandigarh",
    "jamshedpur": "Jharkhand", "ranchi": "Jharkhand", "deoghar": "Jharkhand",
    "mesra": "Jharkhand", "kokrajar": "Assam",
    "patna": "Bihar", "bhagalpur": "Bihar",
    "silchar": "Assam", "tezpur": "Assam", "guwahati": "Assam", "napaam": "Assam",
    "srinagar": "Jammu and Kashmir", "katra": "Jammu and Kashmir", "kashmir": "Jammu and Kashmir",
    "tiruchirappalli": "Tamil Nadu", "trichy": "Tamil Nadu", "kancheepuram": "Tamil Nadu",
    "salem": "Tamil Nadu", "thanjavur": "Tamil Nadu", "sri city": "Andhra Pradesh",
    "chittoor": "Andhra Pradesh", "kurnool": "Andhra Pradesh", "vijayawada": "Andhra Pradesh",
    "agartala": "Tripura", "aizawl": "Mizoram", "shillong": "Meghalaya",
    "nirjuli": "Arunachal Pradesh", "itanagar": "Arunachal Pradesh", "senapati": "Manipur",
    "haridwar": "Uttarakhand", "delhi": "Delhi", "puducherry": "Puducherry",
}


def _canon(state: str) -> str:
    if not state:
        return ""
    s = state.strip()
    return STATE_ALIASES.get(s.lower(), s)


def canonical_state(state: str | None) -> str | None:
    """Map a user-supplied state to its canonical form (or None)."""
    if not state:
        return None
    c = _canon(state)
    # tolerate case differences against the official list
    for st in INDIAN_STATES:
        if st.lower() == c.lower():
            return st
    return c  # unknown but non-empty: keep as-is rather than dropping


def resolve_state(institute: str) -> str | None:
    """Best-effort state for an institute name (None if undeterminable)."""
    text = institute.lower()
    # Pass 1: explicit state name (longest match wins, e.g. "Andhra Pradesh").
    for st in sorted(INDIAN_STATES, key=len, reverse=True):
        if st.lower() in text:
            return st
    for alias, st in STATE_ALIASES.items():
        if alias in text:
            return st
    # Pass 2: city / keyword.
    for city, st in CITY_STATE.items():
        if city in text:
            return st
    # Pass 3: give up -> national fallback.
    return None
