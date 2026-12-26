"""Build deterministic 120-query search benchmark (40 official + 80 unseen dev/holdout) in tests/data/."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "backend" / "tests" / "data" / "search_benchmark_120.json"

# 80 curated dev/holdout queries across all required retrieval categories (split before tuning)
CURATED_80: list[dict] = [
    # --- Exact (10: 5 dev, 5 holdout) ---
    {"id": "B01", "split": "dev", "category": "exact", "query": "Masala Dosa", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {"masala-dosa": 2}, "expect_empty": False},
    {"id": "B02", "split": "dev", "category": "exact", "query": "Butter Chicken", "profile": {"diet": "nonveg", "allergens": [], "city": "Delhi"}, "relevant": {"butter-chicken": 2}, "expect_empty": False},
    {"id": "B03", "split": "dev", "category": "exact", "query": "Idli Sambar", "profile": {"diet": "jain", "allergens": [], "city": "Chennai"}, "relevant": {"idli-sambar": 2}, "expect_empty": False},
    {"id": "B04", "split": "dev", "category": "exact", "query": "Paneer Butter Masala", "profile": {"diet": "jain", "allergens": [], "city": "Delhi"}, "relevant": {"paneer-butter-masala": 2}, "expect_empty": False},
    {"id": "B05", "split": "dev", "category": "exact", "query": "Gulab Jamun", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {"gulab-jamun": 2}, "expect_empty": False},
    {"id": "B06", "split": "holdout", "category": "exact", "query": "Dal Makhani", "profile": {"diet": "veg", "allergens": [], "city": "Pune"}, "relevant": {"dal-makhani": 2}, "expect_empty": False},
    {"id": "B07", "split": "holdout", "category": "exact", "query": "Rasmalai", "profile": {"diet": "jain", "allergens": [], "city": "Hyderabad"}, "relevant": {"rasmalai": 2}, "expect_empty": False},
    {"id": "B08", "split": "holdout", "category": "exact", "query": "Chole Bhature", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {"chole-bhature": 2}, "expect_empty": False},
    {"id": "B09", "split": "holdout", "category": "exact", "query": "Quinoa Salad", "profile": {"diet": "jain", "allergens": ["peanut"], "city": "Bengaluru"}, "relevant": {"quinoa-salad": 2}, "expect_empty": False},
    {"id": "B10", "split": "holdout", "category": "exact", "query": "Pav Bhaji", "profile": {"diet": "veg", "allergens": [], "city": "Mumbai"}, "relevant": {"pav-bhaji": 2}, "expect_empty": False},

    # --- Typo (10: 5 dev, 5 holdout) ---
    {"id": "B11", "split": "dev", "category": "typo", "query": "chikn biriyani", "profile": {"diet": "nonveg", "allergens": [], "city": "Mumbai"}, "relevant": {"hyderabadi-chicken-biryani": 2, "egg-biryani": 1}, "expect_empty": False},
    {"id": "B12", "split": "dev", "category": "typo", "query": "paner buter masla", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {"paneer-butter-masala": 2}, "expect_empty": False},
    {"id": "B13", "split": "dev", "category": "typo", "query": "masla dosai", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {"masala-dosa": 2}, "expect_empty": False},
    {"id": "B14", "split": "dev", "category": "typo", "query": "gulb jamoon", "profile": {"diet": "veg", "allergens": [], "city": "Pune"}, "relevant": {"gulab-jamun": 2}, "expect_empty": False},
    {"id": "B15", "split": "dev", "category": "typo", "query": "schezwan fred rice", "profile": {"diet": "veg", "allergens": [], "city": "Chennai"}, "relevant": {"schezwan-fried-rice": 2}, "expect_empty": False},
    {"id": "B16", "split": "holdout", "category": "typo", "query": "alooo parantha", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {"aloo-paratha": 2}, "expect_empty": False},
    {"id": "B17", "split": "holdout", "category": "typo", "query": "medhu vadaa", "profile": {"diet": "jain", "allergens": [], "city": "Bengaluru"}, "relevant": {"medu-vada": 2}, "expect_empty": False},
    {"id": "B18", "split": "holdout", "category": "typo", "query": "millet khichri", "profile": {"diet": "jain", "allergens": [], "city": "Hyderabad"}, "relevant": {"millet-khichdi": 2}, "expect_empty": False},
    {"id": "B19", "split": "holdout", "category": "typo", "query": "kadhay paneer", "profile": {"diet": "veg", "allergens": [], "city": "Pune"}, "relevant": {"kadai-paneer": 2}, "expect_empty": False},
    {"id": "B20", "split": "holdout", "category": "typo", "query": "muton biriyani", "profile": {"diet": "nonveg", "allergens": [], "city": "Hyderabad"}, "relevant": {"mutton-biryani": 2}, "expect_empty": False},

    # --- Synonym & Regional (12: 6 dev, 6 holdout) ---
    {"id": "B21", "split": "dev", "category": "synonym", "query": "cumin rice", "profile": {"diet": "jain", "allergens": [], "city": "Delhi"}, "relevant": {"jeera-rice": 2}, "expect_empty": False},
    {"id": "B22", "split": "dev", "category": "synonym", "query": "golgappa", "profile": {"diet": "veg", "allergens": [], "city": "Pune"}, "relevant": {"pani-puri": 2}, "expect_empty": False},
    {"id": "B23", "split": "dev", "category": "synonym", "query": "chicken makhani", "profile": {"diet": "nonveg", "allergens": [], "city": "Delhi"}, "relevant": {"butter-chicken": 2}, "expect_empty": False},
    {"id": "B24", "split": "dev", "category": "regional", "query": "chitranna", "profile": {"diet": "jain", "allergens": [], "city": "Bengaluru"}, "relevant": {"lemon-rice": 2}, "expect_empty": False},
    {"id": "B25", "split": "dev", "category": "regional", "query": "puchka", "profile": {"diet": "veg", "allergens": [], "city": "Mumbai"}, "relevant": {"pani-puri": 2}, "expect_empty": False},
    {"id": "B26", "split": "dev", "category": "synonym", "query": "black dal", "profile": {"diet": "veg", "allergens": [], "city": "Pune"}, "relevant": {"dal-makhani": 2}, "expect_empty": False},
    {"id": "B27", "split": "holdout", "category": "synonym", "query": "groundnut chikki", "profile": {"diet": "jain", "allergens": [], "city": "Mumbai"}, "relevant": {"peanut-chikki": 2}, "expect_empty": False},
    {"id": "B28", "split": "holdout", "category": "synonym", "query": "prawns curry", "profile": {"diet": "nonveg", "allergens": [], "city": "Chennai"}, "relevant": {"prawn-curry": 2}, "expect_empty": False},
    {"id": "B29", "split": "holdout", "category": "regional", "query": "batata vada", "profile": {"diet": "veg", "allergens": [], "city": "Mumbai"}, "relevant": {"vada-pav": 2}, "expect_empty": False},
    {"id": "B30", "split": "holdout", "category": "regional", "query": "uddina vada", "profile": {"diet": "jain", "allergens": [], "city": "Bengaluru"}, "relevant": {"medu-vada": 2}, "expect_empty": False},
    {"id": "B31", "split": "holdout", "category": "synonym", "query": "suji upma", "profile": {"diet": "jain", "allergens": [], "city": "Chennai"}, "relevant": {"rava-upma": 2}, "expect_empty": False},
    {"id": "B32", "split": "holdout", "category": "synonym", "query": "pbm", "profile": {"diet": "jain", "allergens": [], "city": "Delhi"}, "relevant": {"paneer-butter-masala": 2}, "expect_empty": False},

    # --- Hinglish & Tamil-English (12: 6 dev, 6 holdout) ---
    {"id": "B33", "split": "dev", "category": "hinglish", "query": "murgh biryani", "profile": {"diet": "nonveg", "allergens": [], "city": "Hyderabad"}, "relevant": {"hyderabadi-chicken-biryani": 2}, "expect_empty": False},
    {"id": "B34", "split": "dev", "category": "hinglish", "query": "anda biryani", "profile": {"diet": "eggetarian", "allergens": [], "city": "Mumbai"}, "relevant": {"egg-biryani": 2}, "expect_empty": False},
    {"id": "B35", "split": "dev", "category": "hinglish", "query": "moongfali nahi, 300 se kam", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {}, "expect_empty": False},
    {"id": "B36", "split": "dev", "category": "tamil_english", "query": "kozhi biryani", "profile": {"diet": "nonveg", "allergens": [], "city": "Chennai"}, "relevant": {"hyderabadi-chicken-biryani": 2}, "expect_empty": False},
    {"id": "B37", "split": "dev", "category": "tamil_english", "query": "peanut vendaam, kaaram venum", "profile": {"diet": "veg", "allergens": [], "city": "Chennai"}, "relevant": {}, "expect_empty": False},
    {"id": "B38", "split": "dev", "category": "hinglish", "query": "kali dal", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {"dal-makhani": 2}, "expect_empty": False},
    {"id": "B39", "split": "holdout", "category": "hinglish", "query": "gosht biryani", "profile": {"diet": "nonveg", "allergens": [], "city": "Mumbai"}, "relevant": {"mutton-biryani": 2}, "expect_empty": False},
    {"id": "B40", "split": "holdout", "category": "hinglish", "query": "sabzi biryani", "profile": {"diet": "veg", "allergens": [], "city": "Chennai"}, "relevant": {"veg-dum-biryani": 2}, "expect_empty": False},
    {"id": "B41", "split": "holdout", "category": "hinglish", "query": "jhinga curry", "profile": {"diet": "nonveg", "allergens": [], "city": "Mumbai"}, "relevant": {"prawn-curry": 2}, "expect_empty": False},
    {"id": "B42", "split": "holdout", "category": "tamil_english", "query": "meen varuval", "profile": {"diet": "nonveg", "allergens": [], "city": "Chennai"}, "relevant": {"fish-fry": 2}, "expect_empty": False},
    {"id": "B43", "split": "holdout", "category": "tamil_english", "query": "eral kulambu", "profile": {"diet": "nonveg", "allergens": [], "city": "Chennai"}, "relevant": {"prawn-curry": 2}, "expect_empty": False},
    {"id": "B44", "split": "holdout", "category": "tamil_english", "query": "muttai biryani", "profile": {"diet": "eggetarian", "allergens": [], "city": "Chennai"}, "relevant": {"egg-biryani": 2}, "expect_empty": False},

    # --- Semantic & Preference (10: 5 dev, 5 holdout) ---
    {"id": "B45", "split": "dev", "category": "semantic", "query": "something like butter chicken but veg", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {"paneer-butter-masala": 2, "kadai-paneer": 1, "dal-makhani": 1}, "expect_empty": False},
    {"id": "B46", "split": "dev", "category": "semantic", "query": "light breakfast south indian", "profile": {"diet": "jain", "allergens": [], "city": "Bengaluru"}, "relevant": {"idli-sambar": 2, "medu-vada": 2, "rava-upma": 2}, "expect_empty": False},
    {"id": "B47", "split": "dev", "category": "semantic", "query": "creamy north indian veg curry", "profile": {"diet": "veg", "allergens": [], "city": "Pune"}, "relevant": {"paneer-butter-masala": 2, "dal-makhani": 2}, "expect_empty": False},
    {"id": "B48", "split": "dev", "category": "semantic", "query": "healthy high protein chicken meal", "profile": {"diet": "nonveg", "allergens": [], "city": "Bengaluru"}, "relevant": {"grilled-chicken-bowl": 2}, "expect_empty": False},
    {"id": "B49", "split": "dev", "category": "semantic", "query": "sweet dessert after dinner", "profile": {"diet": "jain", "allergens": [], "city": "Mumbai"}, "relevant": {"fruit-custard": 2, "rasmalai": 2, "peanut-chikki": 1}, "expect_empty": False},
    {"id": "B50", "split": "holdout", "category": "semantic", "query": "like paneer butter masala but spicier", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {"kadai-paneer": 2, "chilli-paneer": 1}, "expect_empty": False},
    {"id": "B51", "split": "holdout", "category": "semantic", "query": "light evening street snack", "profile": {"diet": "veg", "allergens": [], "city": "Mumbai"}, "relevant": {"bhel-puri": 2, "pani-puri": 2, "dabeli": 1, "vada-pav": 1}, "expect_empty": False},
    {"id": "B52", "split": "holdout", "category": "semantic", "query": "mild comfort rice dish jain", "profile": {"diet": "jain", "allergens": [], "city": "Hyderabad"}, "relevant": {"millet-khichdi": 2, "lemon-rice": 2, "jeera-rice": 1}, "expect_empty": False},
    {"id": "B53", "split": "holdout", "category": "semantic", "query": "spicy indo chinese veg", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {"chilli-paneer": 2, "schezwan-fried-rice": 2, "veg-manchurian": 1}, "expect_empty": False},
    {"id": "B54", "split": "holdout", "category": "semantic", "query": "crispy south indian breakfast", "profile": {"diet": "veg", "allergens": [], "city": "Chennai"}, "relevant": {"masala-dosa": 2, "medu-vada": 2, "mysore-masala-dosa": 1}, "expect_empty": False},

    # --- Negation, Contradiction, Correction, Budget, Group (14: 7 dev, 7 holdout) ---
    {"id": "B55", "split": "dev", "category": "negation", "query": "not non-veg dosa", "profile": {"diet": "nonveg", "allergens": [], "city": "Bengaluru"}, "relevant": {"masala-dosa": 2, "mysore-masala-dosa": 2}, "expect_empty": False},
    {"id": "B56", "split": "dev", "category": "negation", "query": "without peanut sauce masala dosa", "profile": {"diet": "veg", "allergens": [], "city": "Chennai"}, "relevant": {"masala-dosa": 2}, "expect_empty": False},
    {"id": "B57", "split": "dev", "category": "contradiction", "query": "veg chicken biryani", "profile": {"diet": "veg", "allergens": [], "city": "Hyderabad"}, "relevant": {}, "expect_empty": False, "expect_clarify": True},
    {"id": "B58", "split": "dev", "category": "budget", "query": "masala dosa under 250", "profile": {"diet": "veg", "allergens": [], "city": "Mumbai"}, "relevant": {"masala-dosa": 2}, "expect_empty": False},
    {"id": "B59", "split": "dev", "category": "group", "query": "3 meals, 300", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {}, "expect_empty": False, "expect_clarify": True},
    {"id": "B60", "split": "dev", "category": "negation", "query": "not without peanuts", "profile": {"diet": "veg", "allergens": [], "city": "Pune"}, "relevant": {}, "expect_empty": False, "expect_clarify": True},
    {"id": "B61", "split": "dev", "category": "correction", "query": "the menu says \"no peanuts\", masala dosa", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {}, "expect_empty": False, "expect_clarify": True},
    {"id": "B62", "split": "holdout", "category": "negation", "query": "eggless chocolate brownie", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {"chocolate-brownie": 2}, "expect_empty": True},
    {"id": "B63", "split": "holdout", "category": "contradiction", "query": "jain butter chicken", "profile": {"diet": "jain", "allergens": [], "city": "Delhi"}, "relevant": {"butter-chicken": 2}, "expect_empty": False, "expect_clarify": True},
    {"id": "B64", "split": "holdout", "category": "budget", "query": "idli sambar under 300 within 30 minutes", "profile": {"diet": "jain", "allergens": [], "city": "Chennai"}, "relevant": {"idli-sambar": 2}, "expect_empty": False},
    {"id": "B65", "split": "holdout", "category": "negation", "query": "bina dairy ke paneer butter masala", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {"paneer-butter-masala": 2}, "expect_empty": True},
    {"id": "B66", "split": "holdout", "category": "correction", "query": "I used to avoid peanuts, lemon rice", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {}, "expect_empty": False, "expect_clarify": True},
    {"id": "B67", "split": "holdout", "category": "group", "query": "my friend is allergic to peanuts, idli sambar", "profile": {"diet": "veg", "allergens": [], "city": "Chennai"}, "relevant": {}, "expect_empty": False, "expect_clarify": True},
    {"id": "B68", "split": "holdout", "category": "negation", "query": "no peanuts, lemon rice", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {"lemon-rice": 2}, "expect_empty": True},

    # --- No-answer / Impossible (12: 6 dev, 6 holdout) ---
    {"id": "B69", "split": "dev", "category": "no_answer", "query": "sushi", "profile": {"diet": "nonveg", "allergens": [], "city": "Mumbai"}, "relevant": {}, "expect_empty": True},
    {"id": "B70", "split": "dev", "category": "no_answer", "query": "hot tomato soup", "profile": {"diet": "veg", "allergens": [], "city": "Delhi"}, "relevant": {}, "expect_empty": True},
    {"id": "B71", "split": "dev", "category": "no_answer", "query": "paneer biryani", "profile": {"diet": "veg", "allergens": [], "city": "Pune"}, "relevant": {"paneer-biryani": 2}, "expect_empty": True},
    {"id": "B72", "split": "dev", "category": "no_answer", "query": "veg hakka noodles", "profile": {"diet": "veg", "allergens": ["soy"], "city": "Hyderabad"}, "relevant": {"veg-hakka-noodles": 2}, "expect_empty": True},
    {"id": "B73", "split": "dev", "category": "no_answer", "query": "prawn curry", "profile": {"diet": "nonveg", "allergens": ["shellfish"], "city": "Chennai"}, "relevant": {"prawn-curry": 2}, "expect_empty": True},
    {"id": "B74", "split": "dev", "category": "no_answer", "query": "peanut chikki", "profile": {"diet": "veg", "allergens": ["peanut"], "city": "Mumbai"}, "relevant": {"peanut-chikki": 2}, "expect_empty": True},
    {"id": "B75", "split": "holdout", "category": "no_answer", "query": "pepperoni pizza", "profile": {"diet": "nonveg", "allergens": [], "city": "Bengaluru"}, "relevant": {}, "expect_empty": True},
    {"id": "B76", "split": "holdout", "category": "no_answer", "query": "chicken burger", "profile": {"diet": "nonveg", "allergens": [], "city": "Delhi"}, "relevant": {}, "expect_empty": True},
    {"id": "B77", "split": "holdout", "category": "no_answer", "query": "egg fried rice", "profile": {"diet": "nonveg", "allergens": ["egg"], "city": "Chennai"}, "relevant": {"egg-fried-rice": 2}, "expect_empty": True},
    {"id": "B78", "split": "holdout", "category": "no_answer", "query": "veg dum biryani", "profile": {"diet": "veg", "allergens": [], "city": "Bengaluru"}, "relevant": {"veg-dum-biryani": 2}, "expect_empty": True},
    {"id": "B79", "split": "holdout", "category": "no_answer", "query": "crab masala", "profile": {"diet": "nonveg", "allergens": ["shellfish"], "city": "Mumbai"}, "relevant": {"crab-masala": 2}, "expect_empty": True},
    {"id": "B80", "split": "holdout", "category": "no_answer", "query": "chilli paneer", "profile": {"diet": "veg", "allergens": ["soy"], "city": "Pune"}, "relevant": {"chilli-paneer": 2}, "expect_empty": True},
]


def main() -> None:
    intents = json.loads((ROOT / "dataset" / "intents.json").read_text(encoding="utf-8"))
    official_entries = []
    for it in intents:
        exp = it["expect"]
        split = "dev" if it["id"] <= 20 else "holdout"
        official_entries.append(
            {
                "id": f"OFF-{it['id']:02d}",
                "split": split,
                "category": "official_intent",
                "query": it["text"],
                "profile": it["profile"],
                "relevant": {},
                "expect": exp,
                "expect_empty": bool(exp.get("refuse_or_alternative")),
                "expect_clarify": bool(exp.get("asks_clarifying_question")),
            }
        )

    combined = official_entries + CURATED_80
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(combined, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(combined)} labelled queries ({len(official_entries)} official + {len(CURATED_80)} curated) to {OUT_PATH}")


if __name__ == "__main__":
    main()
