"""Recommendation engine.

Pipeline for a candidate:
  1. ELIGIBILITY  -- keep only rows the candidate can actually be allotted
       * gender: females see Female-only + Gender-Neutral; males see Gender-Neutral
       * exam/rank: IIT rows judged on JEE Advanced rank, the rest on Mains rank
       * quota: IITs -> AI; NIT/GFTI -> HS if home-state matches institute else OS
         (national/AI seats at IIITs/GFTIs are open to everyone)
  2. WINDOW       -- hide rows whose cutoffs are far above/below the candidate's
                     rank (no point showing an unreachable reach or a trivial safety)
  3. ADMIT CHANCE -- classify each surviving row High / Good / Moderate / Reach
                     from where the rank sits relative to [opening, closing]
  4. SCORE        -- combine admit chance, institute prestige and interest match
  5. GUIDANCE     -- a short, interest-aware note on why an option is preferable
"""
from __future__ import annotations

from dataclasses import dataclass

from .data_loader import Option, load_options, institute_prestige
from .states import canonical_state

# ---- tunable knobs -----------------------------------------------------------
# How far past the closing rank we still call something a "reach" (cutoffs move
# year to year). Beyond this the option is hidden as effectively unreachable.
MAX_REACH = 0.30          # rank may be up to 30% worse than closing
# Hide options that sit far *beneath* the candidate (huge safety / clutter).
# Drop when even the opening rank is this many times worse than the rank.
MAX_BENEATH_FACTOR = 6.0

CHANCE_ORDER = {"High": 4, "Good": 3, "Moderate": 2, "Reach": 1}

# Female seat labels in the dataset.
_FEMALE_SEAT = "female-only"
_NEUTRAL_SEAT = "gender-neutral"


@dataclass
class Candidate:
    advanced_rank: int | None
    mains_rank: int | None
    gender: str               # "Male" | "Female" | "Other"
    home_state: str | None
    interests: list[str]      # subset of CATEGORY_KEYWORDS keys (+ "undecided")


# ---------------------------------------------------------------------------
# 1. eligibility
# ---------------------------------------------------------------------------
def _gender_ok(cand: Candidate, opt: Option) -> bool:
    g = opt.gender.lower()
    is_female_seat = _FEMALE_SEAT in g
    if cand.gender.lower() == "female":
        return True                      # females eligible for both pools
    # males / other: gender-neutral pool only
    return not is_female_seat


def _quota_ok(cand: Candidate, opt: Option) -> bool:
    if opt.institute_type == "IIT":
        return opt.quota == "AI"
    q = opt.quota
    if q == "AI":
        return True                      # national seats (most IIITs) open to all
    home = canonical_state(cand.home_state)
    inst_state = opt.state
    if q == "HS":
        return bool(home and inst_state and home == inst_state)
    if q == "OS":
        # other-state pool: applicable when the institute is NOT your home state
        # (or when we couldn't resolve the institute's state -> treat as open)
        if inst_state is None:
            return True
        return bool(home) and home != inst_state
    # GO / JK / LA special quotas: only when home state matches.
    if q in {"GO", "JK", "LA"}:
        return bool(home and inst_state and home == inst_state)
    return False


def _relevant_rank(cand: Candidate, opt: Option) -> int | None:
    return cand.advanced_rank if opt.exam == "Advanced" else cand.mains_rank


# ---------------------------------------------------------------------------
# 2 + 3. window + admit chance
# ---------------------------------------------------------------------------
def _admit_chance(rank: int, opening: int, closing: int) -> tuple[str, float] | None:
    """Return (label, probability 0..1) or None if outside the visible window."""
    # beneath: even the first allotted student had a far worse rank than you
    if opening > rank * MAX_BENEATH_FACTOR:
        return None
    if rank <= opening:
        return "High", 0.95
    if rank <= closing:
        # position inside last year's band -> 0.85..0.70
        frac = (rank - opening) / max(closing - opening, 1)
        return "Good", round(0.85 - 0.15 * frac, 3)
    # rank worse than closing -> reach territory
    overshoot = (rank - closing) / closing
    if overshoot > MAX_REACH:
        return None                       # unreachable, hide it
    if overshoot <= 0.10:
        return "Moderate", round(0.55 - overshoot, 3)
    return "Reach", round(0.35 - (overshoot - 0.10), 3)


# ---------------------------------------------------------------------------
# 4. interest scoring
# ---------------------------------------------------------------------------
def _interest_match(cand: Candidate, opt: Option) -> tuple[float, list[str]]:
    """Return (0..1 interest boost, matched-tags) for an option."""
    if not cand.interests or "undecided" in cand.interests:
        # undecided: gently prefer flexible, high-employability branches
        flex = {"coding", "circuit", "core"}
        hit = flex.intersection(opt.categories)
        return (0.3 if hit else 0.0), sorted(hit)
    wanted = set(cand.interests)
    matched = wanted.intersection(opt.categories)
    if not matched:
        return 0.0, []
    return round(min(1.0, 0.5 + 0.25 * len(matched)), 3), sorted(matched)


# ---------------------------------------------------------------------------
# 5. guidance
# ---------------------------------------------------------------------------
_INTEREST_BLURB = {
    "coding": "strong fit for a software / AI career",
    "circuit": "good for core electronics & hardware paths",
    "core": "solid core-engineering branch",
    "research": "research-oriented (dual-degree / science) track",
    "mba": "blends engineering with management",
    "interdisciplinary": "interdisciplinary / emerging field",
}


def _guidance(cand: Candidate, opt: Option, chance: str,
              matched: list[str], prestige: float) -> str:
    bits: list[str] = []
    if matched:
        blurbs = [_INTEREST_BLURB[m] for m in matched if m in _INTEREST_BLURB]
        if blurbs:
            bits.append("; ".join(blurbs))
    if opt.institute_type == "IIT":
        bits.append("an IIT brand")
    elif prestige >= 0.8:
        bits.append("a top-tier institute")
    if chance == "High":
        bits.append("very safe given your rank")
    elif chance == "Good":
        bits.append("comfortably within last year's cutoff")
    elif chance == "Moderate":
        bits.append("a realistic target — cutoffs fluctuate slightly")
    else:
        bits.append("an ambitious reach; keep safer backups too")
    if not bits:
        return "A viable option for your rank."
    return ". ".join(s[0].upper() + s[1:] for s in [", ".join(bits)]) + "."


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------
def recommend(cand: Candidate, limit: int = 60) -> dict:
    options = load_options()
    prestige = institute_prestige()
    results = []
    for opt in options:
        if not _gender_ok(cand, opt):
            continue
        if not _quota_ok(cand, opt):
            continue
        rank = _relevant_rank(cand, opt)
        if rank is None:
            continue
        chance = _admit_chance(rank, opt.opening_rank, opt.closing_rank)
        if chance is None:
            continue
        chance_label, chance_p = chance
        i_boost, matched = _interest_match(cand, opt)
        pres = prestige.get(opt.institute, 0.0)
        # composite score: admit feasibility + interest + prestige
        score = round(0.45 * chance_p + 0.35 * i_boost + 0.20 * pres, 4)
        results.append({
            "institute": opt.institute,
            "institute_type": opt.institute_type,
            "exam": opt.exam,
            "branch": opt.branch,
            "degree": opt.degree,
            "program": opt.program,
            "quota": opt.quota,
            "gender_pool": opt.gender,
            "state": opt.state,
            "opening_rank": opt.opening_rank,
            "closing_rank": opt.closing_rank,
            "your_rank": rank,
            "admit_chance": chance_label,
            "admit_probability": chance_p,
            "interest_match": matched,
            "prestige": pres,
            "score": score,
            "guidance": _guidance(cand, opt, chance_label, matched, pres),
        })

    # Sort: best composite score first; tie-break by admit chance then prestige.
    results.sort(key=lambda r: (r["score"], CHANCE_ORDER[r["admit_chance"]],
                                r["prestige"]), reverse=True)

    top = results[:limit]
    return {
        "count": len(top),
        "total_eligible": len(results),
        "summary": _summary(cand, results),
        "recommendations": top,
    }


def _summary(cand: Candidate, results: list[dict]) -> str:
    if not results:
        return ("No matching options found in this dataset for the given inputs. "
                "Note: the 2025 cutoff sheet only contains OPEN (general) category "
                "seats, so reserved-category candidates won't match here.")
    buckets = {"High": 0, "Good": 0, "Moderate": 0, "Reach": 0}
    for r in results:
        buckets[r["admit_chance"]] += 1
    iits = sum(1 for r in results if r["institute_type"] == "IIT")
    parts = [f"{len(results)} eligible options"]
    if iits:
        parts.append(f"{iits} at IITs")
    parts.append(f"{buckets['High'] + buckets['Good']} are safe/strong matches "
                 f"and {buckets['Moderate'] + buckets['Reach']} are reaches")
    interest_txt = (", ".join(cand.interests) if cand.interests else "no specific")
    parts.append(f"ranked with a bias toward your interests ({interest_txt})")
    return "; ".join(parts) + "."
