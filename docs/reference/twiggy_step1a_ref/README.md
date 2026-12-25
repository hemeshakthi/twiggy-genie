# Twiggy Genie

Gate 1 (in progress). Set `DATABASE_URL`, then:

    pip install -r requirements.txt
    python -m app.seed dataset
    uvicorn app.main:app
    python -m pytest   # use a test database

Test token: POST /api/eval/token {"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}

Rate limits are per client address and in memory (TOKEN_LIMIT, LOGIN_LIMIT). Behind a proxy, run uvicorn with --proxy-headers and --forwarded-allow-ips for that proxy.
