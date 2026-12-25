"""The only place that decides whether a user may have a dish."""
ALLERGENS = {"dairy", "gluten", "peanut", "tree_nut", "soy", "egg", "shellfish"}
DIETS = {"veg": ["veg"], "eggetarian": ["veg", "egg"], "nonveg": ["veg", "egg", "nonveg"], "jain": ["veg"]}

def blocked(diet, allergens, dish):
    reasons = []
    if dish["veg_type"] not in DIETS[diet] or (diet == "jain" and not dish["jain_friendly"]):
        reasons.append("DIET_BLOCKED")
    reasons += [f"ALLERGEN_BLOCKED:{a}" for a in sorted(set(allergens) & set(dish["allergens"]))]
    return reasons

def sql_filter(diet, allergens):
    """Same rule as blocked(), applied inside the query. Tests check the two agree."""
    where = "d.veg_type = any(%s) and not d.allergens && %s::text[]"
    if diet == "jain":
        where += " and d.jain_friendly"
    return where, [DIETS[diet], list(allergens)]
