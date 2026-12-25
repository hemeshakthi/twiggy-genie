import itertools, json, pathlib
import pytest
from fastapi.testclient import TestClient
from app import policy, search
from app.db import connect
from app.main import app
from app.seed import seed, validate

DATA = pathlib.Path(__file__).parents[1] / "dataset"
seed(DATA)
api = TestClient(app)

def token(diet="veg", allergens=(), city="Bengaluru"):
    r = api.post("/api/eval/token", json={"diet": diet, "allergens": list(allergens), "city": city, "budget": 500})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}

def find(h, **params):
    return api.get("/api/search", headers=h, params=params).json()["results"]

def test_counts():
    with connect() as c:
        assert [c.execute(f"select count(*) n from {t}").fetchone()["n"] for t in ("restaurants", "dishes", "concepts")] == [120, 3000, 46]

def test_sql_filter_matches_policy_for_every_diet_and_allergen_pair():
    sets = [()] + [(a,) for a in policy.ALLERGENS] + list(itertools.combinations(sorted(policy.ALLERGENS), 2))
    with connect() as c:
        rows = c.execute("select * from dishes").fetchall()
        for diet, al in itertools.product(policy.DIETS, sets):
            where, args = policy.sql_filter(diet, al)
            got = {x["id"] for x in c.execute(f"select d.id from dishes d where {where}", args)}
            assert got == {d["id"] for d in rows if not policy.blocked(diet, al, d)}, (diet, al)

@pytest.mark.parametrize("q,concept", [("idli sambar", "Idli Sambar"), ("kozhi", "Chettinad Chicken"),
    ("panner buter masala", "Paneer Butter Masala"), ("dosa", "Masala Dosa"),
    ("panner buter", "Paneer Butter Masala"), ("chikn biriyani", "Hyderabadi Chicken Biryani")])
def test_retrieval(q, concept):
    with connect() as c:
        assert concept in search.concepts(c, q)[0]

def test_filters_hold_and_no_description():
    out = find(token(allergens=["peanut"]), max_price=300, max_eta=30)
    assert out and all(x["price"] <= 300 and x["eta_minutes"] <= 30 and "peanut" not in x["allergens"]
                       and x["veg_type"] == "veg" and "description" not in x for x in out)

def test_impossible_requests_return_nothing():
    assert find(token(city="Mumbai", allergens=["tree_nut"]), q="gulab jamun", max_price=1) == []
    assert find(token(city="Pune"), q="paneer biryani") == []

def test_auth_and_bad_input():
    assert api.get("/api/me").status_code == 401
    bad = {"diet": "veg", "city": "Kochi", "budget": 500}
    assert api.post("/api/eval/token", json=bad).status_code == 422
    assert api.post("/api/eval/token", json={**bad, "city": "Pune", "allergens": ["peanutz"]}).status_code == 422

def test_revoked_token():
    h = token()
    with connect() as c:
        c.execute("update tokens set revoked_at=now()")
    assert api.get("/api/me", headers=h).status_code == 401

def test_import_rejects_orphan():
    R, D = (json.loads((DATA / f"{n}.json").read_text()) for n in ("restaurants", "dishes"))
    D[0]["restaurant_id"] = "R999"
    with pytest.raises(ValueError):
        validate(R, D)
