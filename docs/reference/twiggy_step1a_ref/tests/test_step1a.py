from concurrent.futures import ThreadPoolExecutor
from app import main, search
from app.db import connect
from tests.test_gate1 import api, token

def test_f1_best_match_ranks_first():
    with connect() as c:
        user = {"diet": "nonveg", "allergens": [], "city": "Chennai", "lat": 13.08, "lng": 80.27}
        names = [x["concept"] for x in search.dishes(c, user, "chikn biriyani", limit=500)]
    chicken = names.count("Hyderabadi Chicken Biryani")
    assert chicken and set(names[:chicken]) == {"Hyderabadi Chicken Biryani"}

def test_f2_city_any_case():
    assert api.get("/api/me", headers=token(city="  bengaluru ")).json()["city"] == "Bengaluru"

def test_f3_rate_limit(monkeypatch):
    main.hits.clear()
    monkeypatch.setitem(main.LIMITS, "token", 3)
    body = {"diet": "veg", "city": "Pune", "budget": 500}
    codes = [api.post("/api/eval/token", json=body).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    main.hits.clear()
    monkeypatch.setitem(main.LIMITS, "login", 2)
    body = {"email": "no@x.in", "password": "wrongpass1"}
    assert [api.post("/api/login", json=body).status_code for _ in range(3)] == [401, 401, 429]
    main.hits.clear()

def test_f4_parallel_signup():
    with connect() as c:
        c.execute("delete from users where email='race@x.in'")
    body = {"email": "race@x.in", "password": "longpassword", "diet": "veg", "city": "Pune", "budget": 500}
    with ThreadPoolExecutor(8) as pool:
        codes = sorted(pool.map(lambda _: api.post("/api/signup", json=body).status_code, range(8)))
    assert codes == [200] + [409] * 7
    with connect() as c:
        assert c.execute("select count(*) n from users where email='race@x.in'").fetchone()["n"] == 1
