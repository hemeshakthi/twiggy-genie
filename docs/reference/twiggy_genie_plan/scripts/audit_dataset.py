"""Reproduce the facts in docs/AUDIT.md. Usage: python audit_dataset.py <dataset folder>"""
import collections as C, json, pathlib, re, sys
p = pathlib.Path(sys.argv[1])
R = json.loads((p / "restaurants.json").read_text())
D = json.loads((p / "dishes.json").read_text())
rid = {r["id"]: r for r in R}
base = lambda n: re.sub(r" \((Combo|Large|Regular|Special)\)$", "", n)
print("restaurants", len(R), "dishes", len(D), "orphans", sum(d["restaurant_id"] not in rid for d in D))
print("veg types", dict(C.Counter(d["veg_type"] for d in D)), "jain", sum(d["jain_friendly"] for d in D))
print("allergens", dict(C.Counter(a for d in D for a in d["allergens"])), "none", sum(not d["allergens"] for d in D))
print("spice levels", sorted({d["spice_level"] for d in D}))
print("dish names", len({d["name"] for d in D}), "base dishes", len({base(d["name"]) for d in D}))
print("closed", [r["id"] for r in R if not r["is_open"]])
print("non-standard descriptions", [r["id"] for r in R if not r["description"].endswith(", cooked fresh.")])
print("Pune paneer biryani", sum("Paneer Biryani" in d["name"] and rid[d["restaurant_id"]]["city"] == "Pune" for d in D))
