# Twiggy Genie

Gate 1 (in progress). Set `DATABASE_URL`, then:

    pip install -r requirements.txt
    python -m app.seed dataset
    uvicorn app.main:app
    python -m pytest   # use a test database

Test token: POST /api/eval/token {"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}
