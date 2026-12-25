"""Find dish concepts (exact, alias, typo, full text), fuse with RRF, then filter in SQL."""
import math
from .policy import sql_filter
SPEED_KMH = 20

CHANNELS = {
 "exact": "select name from concepts where lower(name)=%(q)s",
 "alias": "select name from concepts where %(q)s = any(aliases)",
 "fuzzy": """select name, s from (select name, greatest(word_similarity(lower(name),%(q)s), word_similarity(%(q)s,lower(name)),
   coalesce((select max(word_similarity(a,%(q)s)) from unnest(aliases) a),0)) s from concepts) x
   where s>0.35 order by s desc, name limit 8""",
 "text": """select name from concepts where to_tsvector('simple',name) @@ plainto_tsquery('simple',%(q)s)
   order by ts_rank(to_tsvector('simple',name), plainto_tsquery('simple',%(q)s)) desc, name""",
}

def concepts(c, query):
    q, scores, how, match = " ".join(query.lower().split()), {}, {}, {}
    for channel, sql in CHANNELS.items():
        for rank, row in enumerate(c.execute(sql, {"q": q}).fetchall(), 1):
            n = row["name"]
            scores[n] = scores.get(n, 0) + 1 / (60 + rank)
            how.setdefault(n, []).append(channel)
            strength = {"exact": 2.0, "alias": 2.0, "text": 1.0}.get(channel) or round(row["s"], 2)
            match[n] = max(match.get(n, 0), strength)
    exact = [n for n in scores if "exact" in how[n] or "alias" in how[n]]
    return (exact or sorted(scores, key=lambda n: (-scores[n], n))), how, match

def km(a, b, x, y):
    p, r = math.radians(a), math.radians(x)
    h = math.sin((r-p)/2)**2 + math.cos(p)*math.cos(r)*math.sin(math.radians(y-b)/2)**2
    return 12742 * math.asin(math.sqrt(h))

def dishes(c, user, query=None, max_price=None, max_eta=None, limit=10):
    where, args = sql_filter(user["diet"], user["allergens"])
    where += " and r.city=%s and r.is_open and d.is_available"
    args.append(user["city"])
    how, match = {}, {}
    if query:
        names, how, match = concepts(c, query)
        where += " and d.concept = any(%s)"
        args.append(names)
    if max_price is not None:
        where += " and d.price <= %s"
        args.append(max_price)
    rows = c.execute(f"""select d.id,d.name,d.concept,d.price,d.veg_type,d.allergens,d.spice_level,d.rating,d.prep_minutes,
      r.id restaurant_id,r.name restaurant,r.lat,r.lng,r.open_hours from dishes d join restaurants r on r.id=d.restaurant_id
      where {where}""", args).fetchall()
    for x in rows:
        x["eta_minutes"] = math.ceil(x["prep_minutes"] + km(user["lat"], user["lng"], x.pop("lat"), x.pop("lng")) / SPEED_KMH * 60)
        x["matched_by"] = how.get(x["concept"], [])
    if max_eta is not None:
        rows = [x for x in rows if x["eta_minutes"] <= max_eta]
    rows.sort(key=lambda x: (-match.get(x["concept"], 0), -x["rating"], x["eta_minutes"], x["price"], x["id"]))
    seen, out = set(), []
    for x in rows:  # one size variant of a dish per restaurant
        if (x["restaurant_id"], x["concept"]) not in seen:
            seen.add((x["restaurant_id"], x["concept"]))
            out.append(x)
    return out[:limit]
