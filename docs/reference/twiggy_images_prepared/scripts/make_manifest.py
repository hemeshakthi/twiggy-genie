"""Build images/manifest.json and images/PROMPTS.md from the dataset."""
import json, pathlib, re
root = pathlib.Path(__file__).parents[1]
D = json.loads((root / "dataset/dishes.json").read_text())
SEEN = {"peanut": "peanuts", "tree_nut": "cashews, almonds or other nuts", "dairy": "cream, butter, cheese, paneer or curd",
        "egg": "egg", "shellfish": "prawns or shellfish", "gluten": "bread or wheat items", "soy": "tofu or soya pieces"}
groups = {}
for d in D:
    groups.setdefault(re.sub(r" \((Combo|Large|Regular|Special)\)$", "", d["name"]), []).append(d)
items, lines = [], ["# Image prompts (one per base dish)\nSave each result in images/raw/ with the file name shown (.png or .jpg).\n"]
for name, rows in sorted(groups.items()):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    declared = set.intersection(*[set(r["allergens"]) for r in rows])
    avoid = ", ".join(v for k, v in SEEN.items() if k not in declared)
    meat = " No meat, fish or egg." if all(r["veg_type"] == "veg" for r in rows) else ""
    prompt = (f"Realistic food photograph of {name}, a single serving, plain presentation, 45-degree view, soft daylight, "
              f"neutral stone table, landscape 4:3, no text, logos, hands or extra dishes. Do not show: {avoid}.{meat}")
    items.append({"concept": name, "slug": slug, "file": f"web/{slug}.webp", "alt": f"Illustrative photo of {name}",
                  "dish_ids": [r["id"] for r in rows], "prompt": prompt, "source": "", "licence": "", "reviewed": False})
    lines.append(f"**{slug}**\n{prompt}\n")
(root / "images/manifest.json").write_text(json.dumps(items, indent=1))
(root / "images/PROMPTS.md").write_text("\n".join(lines))
print(len(items), "concepts,", sum(len(i["dish_ids"]) for i in items), "dishes mapped")
