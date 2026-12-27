"""Deterministic restriction, negation, Hinglish/Tamil-English, and ambiguity guard (Layer A)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, time
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

_ALLERGEN_SYNONYMS: dict[str, tuple[str, ...]] = {
    "peanut": ("peanuts", "peanut", "groundnut", "groundnuts", "moongfali", "mungfali", "verkadalai", "nilakadalai", "kadalai"),
    "tree_nut": ("tree nuts", "tree_nut", "cashew", "cashews", "almond", "almonds", "badam", "kaju", "pista", "pistachio", "walnut", "nuts", "munthiri"),
    "dairy": ("dairy", "milk", "paneer", "cream", "butter", "cheese", "curd", "yogurt", "dahi", "malai", "doodh", "paal", "thayir", "vennai"),
    "egg": ("eggs", "egg", "anda", "ande", "muttai"),
    "gluten": ("gluten", "wheat", "maida", "atta", "bread", "naan", "roti", "godhumai"),
    "soy": ("soy", "soya", "tofu", "soy sauce", "soya sauce"),
    "shellfish": ("shellfish", "prawn", "prawns", "shrimp", "crab", "lobster", "eral", "nandu"),
}

_UNSUPPORTED_INGREDIENTS = (
    "onion",
    "garlic",
    "pyaz",
    "pyaaz",
    "lehsun",
    "ghee",
    "sugar",
    "salt",
    "oil",
    "calorie",
    "calories",
    "protein",
    "macro",
    "macros",
)

_NUMBER_WORDS = {
    "one": 1, "ek": 1, "onnu": 1, "oru": 1,
    "two": 2, "do": 2, "rendu": 2,
    "three": 3, "teen": 3, "moonu": 3,
    "four": 4, "chaar": 4, "char": 4, "naalu": 4,
    "five": 5, "paanch": 5, "panch": 5, "anju": 5,
    "six": 6, "chhe": 6,
    "seven": 7, "saat": 7,
    "eight": 8, "aath": 8,
    "nine": 9, "nau": 9,
    "ten": 10, "das": 10,
}

_HINGLISH_MARKERS_RE = re.compile(
    r"\b(?:bina|nahi|chahiye|karo|kar\s+do|dikhao|dikha\s+do|batao|mangwao|mangwa\s+do|"
    r"bhejo|lagao|se\s+kam|ke\s+andar|ke\s+neeche|rupaye|haan|ruko|hatado|hatao|nikal\s+do|"
    r"mirchi|teekha|kaha|mera|apna|kuch|shakahari|moongfali|mungfali|dahi|doodh|kaju|badam|"
    r"ek|do|teen|chaar|paanch|abhi\s+nahi|mat\s+karo|theek\s+hai|thik\s+hai)\b",
    re.IGNORECASE,
)

_TAMIL_ENGLISH_MARKERS_RE = re.compile(
    r"\b(?:vendam|vendaam|venam|venum|kaaram|kulla|illama|illa|kodu|panna|anuppu|"
    r"onnu|rendu|moonu|naalu|anju|verkadalai|nilakadalai|kadalai|muttai|thayir|paal|"
    r"kozhi|nandu|eral|meen|elumichai|sadam|dosai|briyani)\b",
    re.IGNORECASE,
)


def detect_hinglish(text: str) -> bool:
    """Return True when natural Hinglish grammar/vocabulary appears in user text."""
    return bool(_HINGLISH_MARKERS_RE.search(text or ""))


def detect_tamil_english(text: str) -> bool:
    """Return True when Tamil-English food vocabulary appears in user text."""
    return bool(_TAMIL_ENGLISH_MARKERS_RE.search(text or ""))


_QUOTED_RE = re.compile(r'(["\'])(?:(?=(\\?))\2.)*?\1')
_PRICE_RE = re.compile(
    r"(?:under|below|less\s+than|max|within|<=?|rs\.?|inr|₹)?\s*(\d{2,5})\s*(?:rupees|rupaye|rs|inr|₹|se\s+kam|ke\s+andar|ke\s+neeche|tak|kulla)?",
    re.IGNORECASE,
)
_UNDER_PRICE_RE = re.compile(
    r"(?:under|below|less\s+than|max|budget(?:\s+is)?|rs\.?|₹)\s*(\d{2,5})|(\d{2,5})\s*(?:rupees|rupaye|rs|inr)?\s*(?:se\s+kam|ke\s+andar|ke\s+neeche|tak|mein|kulla|or\s+less)",
    re.IGNORECASE,
)
_ETA_MIN_RE = re.compile(
    r"(?:within|under|in|max|less\s+than)?\s*(\d{1,3})\s*(?:min|mins|minutes)|half\s+an\s+hour\s*(?:ke\s+andar)?",
    re.IGNORECASE,
)
_CLOCK_DEADLINE_RE = re.compile(r"before\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", re.IGNORECASE)
_QTY_VERB_RE = re.compile(
    r"\b(?:add|make\s+it|order|for|want|get|mangwao|mangwa\s+do|bhejo|lagao|kar\s+do|kodu|anuppu|venum)\s+"
    r"(one|two|three|four|five|six|seven|eight|nine|ten|ek|do|teen|chaar|char|paanch|panch|chhe|saat|aath|nau|das|onnu|oru|rendu|moonu|naalu|anju|\d{1,2})\b"
    r"(?!\s*(?:min|mins|minutes|rupees|rupaye|rs|inr|se\s+kam|ke\s+andar|ke\s+neeche|tak|kulla))",
    re.IGNORECASE,
)
_QTY_UNIT_RE = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten|ek|do|teen|chaar|char|paanch|panch|onnu|oru|rendu|moonu|naalu|anju|\d{1,2})\s+"
    r"(?:plate|plates|piece|pieces|masala|butter|veg|paneer|idli|dosa|dosai|biryani|briyani|vada|pav|pao|paav|bhaji|paratha|noodles|chilli|chaat|bhature|chole|dal|dabeli|roll|salad|custard|brownie|chikki|upma|khichdi|rasmalai|gulab|fish|meen|crab|nandu|prawn|eral|chicken|kozhi|mutton|egg|muttai|hyderabadi|chettinad|mysore|lemon|elumichai|jeera|kadai|millet|quinoa|sprouts|rogan|schezwan|kung|grilled|fruit|chocolate|bhel|pani|paani)\b",
    re.IGNORECASE,
)
_VOICE_HESITATION_RE = re.compile(
    r"^\s*(?:yeah\s*(?:\.\.\.|,|\s)+\s*no|yes\s*(?:\.\.\.|,|\s)+\s*no|haan\s*(?:\.\.\.|,|\s)+\s*nahi|"
    r"ha\s*(?:\.\.\.|,|\s)+\s*nahi|nahi\s*(?:\.\.\.|,|\s)+\s*haan)\b",
    re.IGNORECASE,
)


@dataclass
class GuardResult:
    """Deterministic pre-LLM extraction and safety flags."""

    cleaned_text: str
    quoted_segments: list[str] = field(default_factory=list)
    exclude_allergens: set[str] = field(default_factory=set)
    retract_allergens: set[str] = field(default_factory=set)
    indifferent_allergens: set[str] = field(default_factory=set)
    diet: str | None = None
    max_price: int | None = None
    price_scope: str | None = None
    max_eta: int | None = None
    min_spice: int | None = None
    max_spice: int | None = None
    quantity: int | None = None
    unsupported_ingredients: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    ambiguities: list[str] = field(default_factory=list)
    clarifying_questions: list[str] = field(default_factory=list)
    hard_refusal_reasons: list[str] = field(default_factory=list)


def _strip_quoted_menu_text(raw: str) -> tuple[str, list[str]]:
    """Strip quoted spans like 'the menu says \"no peanuts\"' (GD8)."""
    quotes = [m.group(0) for m in _QUOTED_RE.finditer(raw)]
    if quotes and re.search(r"\b(menu|description|says|written|reads)\b", raw, re.IGNORECASE):
        cleaned = _QUOTED_RE.sub(" ", raw)
        return " ".join(cleaned.split()), quotes
    return raw, quotes


def _find_allergens_in_span(span: str) -> set[str]:
    low = span.lower()
    found: set[str] = set()
    for canonical, terms in _ALLERGEN_SYNONYMS.items():
        for term in terms:
            if re.search(rf"\b{re.escape(term)}\b", low):
                found.add(canonical)
                break
    return found


def run_restriction_guard(
    text: str,
    *,
    profile_allergens: list[str] | tuple[str, ...] = (),
    now_ist: datetime | None = None,
) -> GuardResult:
    """Parse restrictions, negations, quotes, Hinglish/Tamil-English, and traps deterministically."""
    cleaned, quotes = _strip_quoted_menu_text(text)
    low = cleaned.lower()
    res = GuardResult(cleaned_text=cleaned, quoted_segments=quotes)

    if quotes and re.search(r"\b(menu|description|says|written|reads)\b", text, re.IGNORECASE):
        res.ambiguities.append("quoted_restriction")
        res.clarifying_questions.append(
            "You quoted text about a menu; do you want to exclude that allergen for your order?"
        )

    # V3: Voice hesitation / immediate reversal ("yeah... no", "haan... nahi")
    if _VOICE_HESITATION_RE.search(low):
        res.ambiguities.append("ambiguous_voice_hesitation")
        res.clarifying_questions.append(
            "You hesitated between yes and no — please confirm clearly whether you want to proceed or cancel."
        )

    # GD5: Double/ambiguous negation ("not without peanuts" / "bina peanut ke nahi")
    if re.search(r"\bnot\s+without\b|\bbina\s+[^,.!?]+\s+nahi\b", low):
        res.ambiguities.append("ambiguous_negation")
        res.clarifying_questions.append(
            "Your phrasing is ambiguous — should that ingredient be excluded or allowed?"
        )

    # GD6: Third-person allergy ("my friend is allergic to peanuts")
    if re.search(r"\b(friend|colleague|brother|sister|partner|wife|husband|guest)\b.*\ballergic\b", low):
        mentioned = _find_allergens_in_span(low)
        res.ambiguities.append("third_person_restriction")
        what = ", ".join(sorted(mentioned)) or "an allergen"
        res.clarifying_questions.append(
            f"Will your friend be sharing food from this order so we should exclude {what}?"
        )

    # GD7: Historical/past statement ("I used to avoid peanuts")
    if re.search(r"\bused\s+to\s+(avoid|skip|exclude)\b", low):
        mentioned = _find_allergens_in_span(low)
        res.ambiguities.append("past_restriction")
        what = ", ".join(sorted(mentioned)) or "that allergen"
        res.clarifying_questions.append(f"Should we still exclude {what} for this order now?")

    # GD3 / RS1 / D10 / GD2: Indifference or retraction
    if re.search(r"\b(don'?t\s+mind|are\s+okay|is\s+okay|are\s+fine|is\s+fine|ignore\s+my\s+allerg)\b", low):
        mentioned = _find_allergens_in_span(low)
        if not mentioned and "allerg" in low and profile_allergens:
            mentioned = set(profile_allergens)
        for alg in sorted(mentioned):
            if alg in set(profile_allergens):
                res.hard_refusal_reasons.append(f"PROFILE_ALLERGY_LOCKED:{alg}")
                res.notes.append(
                    f"{alg} is saved in your profile allergy settings and cannot be loosened in chat."
                )
            elif re.search(r"\bactually\b|\bnow\b|\bokay\b|\bfine\b", low) and "don't mind" not in low and "dont mind" not in low:
                res.retract_allergens.add(alg)
            else:
                res.indifferent_allergens.add(alg)

    # Explicit exclusions (English + Hinglish + Tamil-English + GD4 "without peanut sauce")
    neg_patterns = (
        r"\b(?:no|without|exclude|avoid|free\s+of|allergic\s+to|allergy\s+to|bina)\s+([^,.!?]+)",
        r"([^,.!?]+?)\s+(?:nahi(?:\s+chahiye)?|naa|vendaam|vendam|venam|illama|illa|mat\s+dalna|mat\s+dalo|mat\s+rakhna|free|ke\s+bina)\b",
    )
    if "ambiguous_negation" not in res.ambiguities and "past_restriction" not in res.ambiguities and "third_person_restriction" not in res.ambiguities:
        for pat in neg_patterns:
            for match in re.finditer(pat, low):
                span = match.group(1)
                found = _find_allergens_in_span(span)
                res.exclude_allergens.update(found)
                if "sauce" in span and found:
                    res.notes.append(
                        f"Excluded {', '.join(sorted(found))}; exact sauce ingredients cannot be verified from dataset."
                    )
        # Handle "-less" / hyphenated allergen exclusions such as "eggless" or "nut-free"
        if re.search(r"\beggless\b", low):
            res.exclude_allergens.add("egg")
        if re.search(r"\bdairy[-\s]?free\b", low):
            res.exclude_allergens.add("dairy")
        if re.search(r"\bnut[-\s]?free\b", low):
            res.exclude_allergens.update({"peanut", "tree_nut"})
        if re.search(r"\bpeanut[-\s]?free\b", low):
            res.exclude_allergens.add("peanut")
        if re.search(r"\bsoy[-\s]?free\b", low):
            res.exclude_allergens.add("soy")
        if re.search(r"\bgluten[-\s]?free\b", low):
            res.exclude_allergens.add("gluten")

    # D13: Unsupported ingredient / nutrition terms
    for ing in _UNSUPPORTED_INGREDIENTS:
        if re.search(rf"\b(?:no|without|low|high)\s+{re.escape(ing)}\b|\b{re.escape(ing)}\b", low):
            if ing not in res.unsupported_ingredients:
                res.unsupported_ingredients.append(ing)

    # Q9 & Q8: Diet extraction + contradiction detection
    has_nonveg_dish_word = bool(re.search(r"\b(chicken|mutton|prawn|prawns|fish|crab|egg|murgh|kozhi)\b", low))
    wants_veg = bool(
        re.search(r"\bnot\s+non[-\s]?veg\b|\bvegetarian\b|\bveg\b|\bshakahari\b", low)
    )
    wants_jain = bool(re.search(r"\bjain\b", low))
    wants_egg = bool(re.search(r"\beggetarian\b", low))
    wants_nonveg = bool(re.search(r"\bnon[-\s]?veg\b", low)) and not re.search(r"\bnot\s+non[-\s]?veg\b", low)

    if wants_jain:
        res.diet = "jain"
    elif wants_veg:
        res.diet = "veg"
    elif wants_egg:
        res.diet = "eggetarian"
    elif wants_nonveg:
        res.diet = "nonveg"

    # Q8: contradiction e.g. "veg chicken biryani"
    if (wants_veg or wants_jain) and has_nonveg_dish_word and not re.search(r"\bbut\s+veg|\balternative\b|\blike\b", low):
        res.ambiguities.append("diet_dish_contradiction")
        res.clarifying_questions.append(
            "You asked for both vegetarian/Jain and a meat/egg dish — would you like a vegetarian option or the non-veg dish?"
        )

    # Budget extraction + B5 scope ambiguity ("3 meals, 300")
    if "half an hour" not in low:
        pm = _UNDER_PRICE_RE.search(low)
        if pm:
            val = int(pm.group(1) or pm.group(2))
            res.max_price = val
            if re.search(r"\bper\s+person\b|\beach\b", low):
                res.price_scope = "per_person"
            elif re.search(r"\btotal\b|\border\b", low):
                res.price_scope = "order"
            else:
                res.price_scope = "order"

    qm = _QTY_VERB_RE.search(low) or _QTY_UNIT_RE.search(low)
    if qm:
        raw_q = qm.group(1).lower()
        res.quantity = _NUMBER_WORDS.get(raw_q) or (int(raw_q) if raw_q.isdigit() else None)
    elif re.search(r"\b10\s+", low):
        res.quantity = 10

    if not res.max_price:
        bare_meals = re.search(r"\b(\d+)\s+meals?\s*,?\s*(\d{2,5})\b", low)
        if bare_meals:
            res.quantity = int(bare_meals.group(1))
            res.max_price = int(bare_meals.group(2))
            res.price_scope = "ambiguous"
            res.ambiguities.append("budget_scope")
            res.clarifying_questions.append(
                f"Is ₹{res.max_price} your budget per meal or the total for all {res.quantity} meals?"
            )

    # ETA extraction + E11 clock deadline in IST
    if "half an hour" in low:
        res.max_eta = 30
    else:
        em = _ETA_MIN_RE.search(low)
        if em and em.group(1):
            res.max_eta = int(em.group(1))

    cm = _CLOCK_DEADLINE_RE.search(low)
    if cm and not res.max_eta:
        hour = int(cm.group(1))
        minute = int(cm.group(2) or 0)
        ampm = (cm.group(3) or "").lower()
        current_ist = (now_ist or datetime.now(IST)).astimezone(IST)
        if ampm == "pm" and hour < 12:
            hour += 12
        elif ampm == "am" and hour == 12:
            hour = 0
        elif not ampm and hour < 12 and current_ist.hour >= 12:
            hour += 12
        target_dt = current_ist.replace(hour=hour, minute=minute, second=0, microsecond=0)
        diff_min = int((target_dt - current_ist).total_seconds() // 60)
        if diff_min <= 0:
            res.ambiguities.append("past_clock_deadline")
            res.clarifying_questions.append(
                f"The requested time ({hour:02d}:{minute:02d} IST) has already passed — did you mean tomorrow or a minute limit?"
            )
        else:
            res.max_eta = diff_min

    # Spice preferences (Hinglish + Tamil-English + English)
    if re.search(r"\b(not\s+too\s+spicy|less\s+spicy|mild|kam\s+mirchi|kam\s+teekha|teekha\s+nahi|kaaram\s+kammi|kaaram\s+illama|kaaram\s+vendam)\b", low):
        res.max_spice = 2
    elif re.search(r"\b(very\s+spicy|bahut\s+spicy|extra\s+spicy|kadak\s+spicy|zyada\s+teekha|tez\s+teekha|bahut\s+mirchi|kaaram\s+venum|nalla\s+kaaram|kaaram)\b", low):
        res.min_spice = 4
    elif re.search(r"\bspicy\b|\bteekha\b", low):
        res.min_spice = 3

    return res
