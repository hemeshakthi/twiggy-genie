import hashlib, hmac, os, secrets, threading, time
from collections import defaultdict, deque
from typing import Literal
import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field
from . import search
from .db import connect

app = FastAPI(title="Twiggy Commerce API")

# Per client address, per minute. In memory: valid for the single instance we deploy.
LIMITS = {"token": int(os.getenv("TOKEN_LIMIT", 60)), "login": int(os.getenv("LOGIN_LIMIT", 10))}
hits, lock = defaultdict(deque), threading.Lock()

def limit(name):
    def check(request: Request):
        now = time.monotonic()
        with lock:
            q = hits[name, request.client.host if request.client else ""]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= LIMITS[name]:
                raise HTTPException(429, "Too many requests", headers={"Retry-After": "60"})
            q.append(now)
    return Depends(check)

class Profile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[Literal["dairy", "gluten", "peanut", "tree_nut", "soy", "egg", "shellfish"]] = []
    city: str
    budget: int = Field(gt=0)

class Login(BaseModel):
    email: str = Field(min_length=3)
    password: str = Field(min_length=8)

class Signup(Login, Profile):
    pass

def scrypt(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)

def create_user(c, p, email=None, password=None):
    at = c.execute("""select city, avg(lat) lat, avg(lng) lng from restaurants
      where lower(city)=lower(%s) group by city""", [p.city.strip()]).fetchone()
    if at is None:
        raise HTTPException(422, "Unsupported city")
    return c.execute("""insert into users(email,password,diet,allergens,city,lat,lng,budget)
      values(%s,%s,%s,%s,%s,%s,%s,%s) returning id""",
      [email, password, p.diet, p.allergens, at["city"], at["lat"], at["lng"], p.budget]).fetchone()["id"]

def issue(c, user_id):
    token = secrets.token_urlsafe(32)
    c.execute("insert into tokens values(%s,%s,now()+interval '45 days')", [hashlib.sha256(token.encode()).hexdigest(), user_id])
    return {"token": token}

@app.post("/api/eval/token", dependencies=[limit("token")])
def eval_token(p: Profile):
    with connect() as c:
        return issue(c, create_user(c, p))

@app.post("/api/signup", dependencies=[limit("token")])
def signup(p: Signup):
    salt = secrets.token_bytes(16)
    stored = salt.hex() + ":" + scrypt(p.password, salt).hex()
    try:
        with connect() as c:
            return issue(c, create_user(c, p, p.email.lower(), stored))
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409, "Email already registered")

@app.post("/api/login", dependencies=[limit("login")])
def login(p: Login):
    with connect() as c:
        u = c.execute("select id,password from users where email=%s", [p.email.lower()]).fetchone()
        if u:
            salt, good = u["password"].split(":")
            if hmac.compare_digest(scrypt(p.password, bytes.fromhex(salt)).hex(), good):
                return issue(c, u["id"])
    raise HTTPException(401, "Wrong email or password")

def current_user(authorization: str = Header("")):
    token = authorization.removeprefix("Bearer ")
    with connect() as c:
        u = c.execute("""select u.id,diet,allergens,city,lat,lng,budget from tokens t join users u on u.id=t.user_id
          where t.hash=%s and t.expires_at>now() and t.revoked_at is null""",
          [hashlib.sha256(token.encode()).hexdigest()]).fetchone()
    if not u:
        raise HTTPException(401, "Invalid or expired token")
    return u

@app.get("/api/me")
def me(u=Depends(current_user)):
    return u

@app.get("/api/search")
def find(q: str | None = None, max_price: int | None = None, max_eta: int | None = None, u=Depends(current_user)):
    with connect() as c:
        return {"results": search.dishes(c, u, q, max_price, max_eta), "eta_basis": "city centre estimate"}
