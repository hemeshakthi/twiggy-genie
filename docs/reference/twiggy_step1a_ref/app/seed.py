"""Validate the whole dataset, then load it in one transaction. Usage: python -m app.seed dataset"""
import json, pathlib, re, sys
from .db import connect
from .policy import ALLERGENS
HERE = pathlib.Path(__file__).parent

def concept(name):
    return re.sub(r" \((Combo|Large|Regular|Special)\)$", "", name)

def validate(R, D):
    ids = {r["id"] for r in R}
    errors = []
    if len(ids) != len(R) or len({d["id"] for d in D}) != len(D):
        errors.append("duplicate ids")
    for d in D:
        if d["restaurant_id"] not in ids or d["price"] <= 0 or set(d["allergens"]) - ALLERGENS:
            errors.append(f"bad dish {d['id']}")
    if errors:
        raise ValueError(errors[:20])

def seed(folder):
    R, D = (json.loads((pathlib.Path(folder) / f"{n}.json").read_text()) for n in ("restaurants", "dishes"))
    validate(R, D)
    aliases = json.loads((HERE / "ontology.json").read_text())["aliases"]
    names = {concept(d["name"]) for d in D}
    if set(aliases) - names:
        raise ValueError(f"unknown concepts in ontology: {set(aliases) - names}")
    with connect() as c, c.cursor() as q:
        q.execute((HERE / "schema.sql").read_text())
        q.executemany("insert into concepts values(%s,%s) on conflict(name) do update set aliases=excluded.aliases",
                      [(n, aliases.get(n, [])) for n in names])
        rk = "id name city cuisine description lat lng rating open_hours is_open price_band".split()
        q.executemany(f"insert into restaurants({','.join(rk)}) values({','.join(['%s']*len(rk))}) on conflict do nothing",
                      [[r[k] for k in rk] for r in R])
        dk = "id restaurant_id name veg_type jain_friendly spice_level allergens price prep_minutes rating".split()
        q.executemany(f"insert into dishes({','.join(dk)},concept) values({','.join(['%s']*(len(dk)+1))}) on conflict do nothing",
                      [[d[k] for k in dk] + [concept(d["name"])] for d in D])
    return len(R), len(D), len(names)

if __name__ == "__main__":
    print("restaurants, dishes, concepts:", seed(sys.argv[1]))
