# UI edge cases (adds to TRACEABILITY.md, which stays in force)
All planned, none run.

| ID | Trigger | Expected UI | API / backend state | Recovery | Test |
|---|---|---|---|---|---|
| UE1 | Empty search | reason and soft filters to remove | 200 empty, unchanged | edit filters | component |
| UE2 | Unsupported city | list of cities | 422, unchanged | choose one | e2e |
| UE3 | Closed restaurant | closed label, alternatives | add rejected | pick another | e2e |
| UE4 | Dish unavailable or price changed | difference highlighted | STALE, no order | preview again | e2e |
| UE5 | Confirmation timer ends | button replaced by Preview again | EXPIRED | preview | e2e, fake clock |
| UE6 | Double click | one spinner | one order | - | e2e |
| UE7 | Offline | banner, writes disabled | unchanged | reconnect refetches | e2e |
| UE8 | Backend down | full-page retry | - | retry | e2e |
| UE9 | LLM down or 429 | chat banner, browse link | no partial write | retry later | integration |
| UE10 | Stream breaks | "interrupted", cart refetched | completed writes stay | resend same id | integration |
| UE11 | Tracking stream lost | "reconnecting" | current state refetched | automatic | e2e |
| UE12 | Session expiry | login, return to route | 401 | sign in | e2e |
| UE13 | Two tabs | stale tab refreshes | version conflict | retry | e2e |
| UE14 | Refresh mid-checkout | preview refetched or remade | one live confirmation | - | e2e |
| UE15 | Mobile keyboard | composer stays visible | - | - | device |
| UE16 | Mic denied / misheard | text input; edit transcript | no write | type | manual |
| UE17 | Owner leaves / member removed | status shown | expired / lines removed | new group | e2e |
| UE18 | Invite abused | "link not valid" | 404 or 429 | new link | integration |
| UE19 | Weather fails | time-only row, no weather text | 200, weather null | - | integration |
| UE20 | Missing metadata | "not provided", nothing invented | - | - | component |
| UE21 | Screen reader, keyboard | all journeys completable | - | - | axe + manual |
| UE22 | Slow database | skeleton then timeout message | pool timeout, no write | retry | integration |
| UE23 | Server restart | brief retry state | state kept in database | automatic | staging |
| UE24 | Order saved, response lost | "checking your order" | one order | show it | integration |
