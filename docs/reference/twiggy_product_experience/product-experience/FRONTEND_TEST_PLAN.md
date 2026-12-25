# Frontend test plan
| Level | Tool | Covers |
|---|---|---|
| Component | Vitest, Testing Library (msw allowed here only) | states, blocked reasons, forms |
| Integration | pytest against real PostgreSQL | every API row |
| End to end | Playwright against real backend; LLM replaced by a scripted test adapter, plus a few live-model runs | J0-J9 |
| Accessibility | axe in Playwright, keyboard pass, one screen reader pass | S01-S15 |
| Responsive | 360, 768, 1280 widths | no sideways scroll |
| Failure | route blocking, fake clock, LLM off | UE1-UE24 |
| Live | manual on phone and desktop after each deploy | J1-J3 |

A feature is done when its API test, journey test and live check pass. Report local and live results separately.
