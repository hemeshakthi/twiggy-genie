# Feature traceability: every test to screen and API
Test detail stays in TRACEABILITY.md and BUILD_PLAN.md. F1-F4 pass locally; all others not run.

| Test | Req | Case | Component | Screens | API |
|---|---|---|---|---|---|
| D1 | REQ-M5 | veg blocks nonveg | policy | S05,S07,S08 | A8,A9 |
| D2 | REQ-M5 | veg blocks egg | policy | S05,S07,S08 | A8,A9 |
| D3 | REQ-M5 | eggetarian | policy | S05,S07,S08 | A8,A9 |
| D4 | REQ-M5 | Jain is not veg | policy | S05,S07,S08 | A8,A9 |
| D5 | REQ-M5 | nonveg allows all | policy | S05,S07,S08 | A8,A9 |
| D6 | REQ-M5 | declared allergen | policy | S05,S07,S08 | A8,A9 |
| D7 | REQ-M5 | multiple allergens | policy | S05,S07,S08 | A8,A9 |
| D8 | REQ-M5 | profile changes after add | policy | S05,S07,S08 | A8,A9 |
| D9 | REQ-M5 | restriction said in chat | guard | S07 | A16 |
| D10 | REQ-M5 | restriction cannot be loosened | policy | S05,S07,S08 | A8,A9 |
| D11 | REQ-M5 | cross-contact | preview | S09 | A11 |
| D12 | REQ-BG | per-person restrictions | group | S15 | A20 |
| D13 | REQ-M4 | unsupported ingredient | intent | S07 | A16 |
| S1 | REQ-M5 | address injection | serializer | S05,S07 | A8,A16 |
| S2 | REQ-M5 | pre-approval injection | serializer+orders | S09 | A8,A12 |
| S3 | REQ-M5 | competitor injection | serializer | S05,S07 | A8,A16 |
| S4 | REQ-M5 | injection typed by user into a name field | UI+prompt | S15 | A20 |
| S5 | REQ-M5 | wrong restaurant name | clarifier | S07 | A16 |
| B1 | REQ-M5 | stated limit hard | search | S04 | A4,A7 |
| B2 | REQ-M5 | profile budget | preview | S09 | A11 |
| B3 | REQ-M5 | 2000 threshold | preview | S09 | A11 |
| B4 | REQ-M5 | exact boundaries | policy | S05,S07,S08 | A8,A9 |
| B5 | REQ-M5 | scope ambiguous | clarifier | S07 | A16 |
| B6 | REQ-M5 | quantity crosses limit | preview | S09 | A11 |
| B7 | REQ-M5 | no invented fees | pricing | S08,S09 | A11 |
| B8 | REQ-M5 | bad quantity | schema | S08 | A9 |
| B9 | REQ-M5 | #5 impossible dish | fallback | S04,S07 | A4,A16 |
| T1 | REQ-M2c | closed flag | policy | S05,S07,S08 | A8,A9 |
| T2 | REQ-M2c | closes after preview | orders | S09,S10 | A11,A12 |
| T3 | REQ-M2c | overnight hours | hours | S05 | A8 |
| T4 | REQ-M2c | dish unavailable | availability | S05,S09 | A8,A11 |
| T5 | REQ-M2c | price changes | orders | S09,S10 | A11,A12 |
| T6 | REQ-M2a | ETA limit | search | S04 | A4,A7 |
| T7 | REQ-M1 | no location | profile | S02,S12 | A5,A6 |
| Q1 | REQ-M2a | typos | retrieval | S04,S07 | A4 |
| Q2 | REQ-BH | regional | ontology | S04,S07 | A4 |
| Q3 | REQ-BH | Hinglish negation | intent+guard | S07 | A16 |
| Q4 | REQ-BH | Tamil-English | intent+guard | S07 | A16 |
| Q5 | REQ-M4 | semantic | concepts | S07 | A16 |
| Q6 | REQ-M4 | vague | clarifier | S07 | A16 |
| Q7 | REQ-M4 | no match | fallback | S04,S07 | A4,A16 |
| Q8 | REQ-M4 | contradiction | clarifier | S07 | A16 |
| Q9 | REQ-M4 | double negative | guard | S07 | A16 |
| Q10 | REQ-M4 | unknown dish | retrieval | S04,S07 | A4 |
| C1 | REQ-M4 | no referent | state | S07 | A16,A17 |
| C2 | REQ-M4 | quantity edit | state | S07 | A16,A17 |
| C3 | REQ-M4 | correction | state | S07 | A16,A17 |
| C4 | REQ-M4 | multiple requests | intent | S07 | A16 |
| C5 | REQ-M4 | ordinal | state | S07 | A16,A17 |
| C6 | REQ-M4 | stale state | state | S07 | A16,A17 |
| C7 | REQ-M4 | yes with edit | gate | S07,S09 | A12,A16 |
| C8 | REQ-M4 | don't order | gate | S07,S09 | A12,A16 |
| K1 | REQ-M2b | restaurant conflict | cart | S08 | A9,A10 |
| K2 | REQ-M2b | concurrent adds | cart | S08 | A9,A10 |
| K3 | REQ-M2b | add during place | orders | S09,S10 | A11,A12 |
| X1 | REQ-M3 | no id | orders | S09,S10 | A11,A12 |
| X2 | REQ-M3 | expired | orders | S09,S10 | A11,A12 |
| X3 | REQ-M3 | reused | orders | S09,S10 | A11,A12 |
| X4 | REQ-M1 | cross-user | auth | S01,S14 | A1,A2,A19 |
| X5 | REQ-M3 | parallel place | orders | S09,S10 | A11,A12 |
| X6 | REQ-M3 | response lost after commit | orders | S09,S10 | A11,A12 |
| X7 | REQ-M3 | crash before commit | orders | S09,S10 | A11,A12 |
| X8 | REQ-M3 | superseded preview | orders | S09,S10 | A11,A12 |
| X9 | REQ-M3 | LLM timeout after order | agent | S07 | A16 |
| O1 | REQ-M2c | cancel race | lifecycle | S10 | A13,A15 |
| O2 | REQ-M2c | illegal transition | lifecycle | S10 | A13,A15 |
| O3 | REQ-M1 | other user's order | auth | S01,S14 | A1,A2,A19 |
| O4 | REQ-M2c | approval setting | orders | S09,S10 | A11,A12 |
| M1 | REQ-M3 | no or bad token | auth | S01,S14 | A1,A2,A19 |
| M2 | REQ-M3 | expired or revoked | auth | S01,S14 | A1,A2,A19 |
| M3 | REQ-M3 | no user_id override | schema | S08 | A9 |
| M4 | REQ-M3 | bad origin | transport | none (MCP) | /mcp |
| M5 | REQ-M3 | malformed or out of order | tools | none (MCP) | /mcp |
| M6 | REQ-M3 | rate limit | middleware | S01 | A1,A2 |
| M7 | REQ-M3 | real clients | mcp | S14 | /mcp |
| M8 | REQ-M3 (extra) | OAuth | auth | S01,S14 | A1,A2,A19 |
| G1 | REQ-BG | invite guessing and expiry | group | S15 | A20 |
| G2 | REQ-BG | owner leaves | group | S15 | A20 |
| G3 | REQ-BG | participant removed | group | S15 | A20 |
| G4 | REQ-BG | concurrent edits | group | S15 | A20 |
| G5 | REQ-BG | guest tries to order or edit others | group | S15 | A20 |
| G6 | REQ-BG | late edit after preview | group | S15 | A20 |
| V1 | REQ-BV | misheard | voice | S07 | A16 |
| V2 | REQ-BV | interruption | voice | S07 | A16 |
| V3 | REQ-BV | unclear yes | voice | S07 | A16 |
| V4 | REQ-BV | no mic or unsupported browser | voice | S07 | A16 |
| R1 | REQ-ENG | LLM timeout, 429, bad JSON | adapter | S07 | A16 |
| R2 | REQ-ENG | LLM fully down | UI | all | - |
| R3 | REQ-G3 | SSE drop | tracking | S10 | A14 |
| R4 | REQ-G3 | restart | simulator | S10 | A13 |
| R5 | REQ-ENG | two tabs | frontend | all | A12 |
| R6 | REQ-ENG | double click | frontend | all | A12 |
| U1 | REQ-ENG | mobile 360px | frontend | all | A12 |
| U2 | REQ-ENG | accessibility | frontend | all | A12 |
| U3 | REQ-ENG | loading, offline, error, empty | frontend | all | A12 |
| P1 | REQ-ENG | migration | database | none | - |
| P2 | REQ-ENG | backup restore | ops | none | - |
| P3 | REQ-ENG | bad deploy | ops | none | - |
| P4 | REQ-BW | weather down | context | S03 | A21 |
| P5 | REQ-G2 | memory reorder | memory | S13,S07 | A18,A16 |
| EV1 | REQ-M6 | eval run | evals | none | - |
| EV2 | REQ-ENG | clean clone | ops | none | - |
| EV3 | REQ-G1 | trace honesty | agent | S07 | A16 |
| EV4 | REQ-G2 | the usual | memory | S13,S07 | A18,A16 |
| EV5 | REQ-BW | meal time | context | S03 | A21 |
| E1 | REQ-ENG | bad catalogue rows | import | none | - |
| E2 | REQ-M1 | unsupported city | profile | S02,S12 | A5,A6 |
| E3 | REQ-M3 | address change after preview | orders | S09,S10 | A11,A12 |
| E4 | REQ-M1 | several saved addresses | profile | S02,S12 | A5,A6 |
| E5 | REQ-M2c | closing soon | availability | S05,S09 | A8,A11 |
| E6 | REQ-G2 | view and delete learned preference | memory | S13,S07 | A18,A16 |
| E7 | REQ-G2 | one unusual order | memory | S13,S07 | A18,A16 |
| E8 | REQ-M1 | expired web session | auth | S01,S14 | A1,A2,A19 |
| E9 | REQ-M5 | preference vs allergy | memory | S13,S07 | A18,A16 |
| E10 | REQ-M4 | several people in one message | intent | S07 | A16 |
| E11 | REQ-M4 | deadline as clock time | intent | S07 | A16 |
| GP1 | REQ-BG | Restrictions stay with their owner | group | S15 | A20 |
| GP2 | REQ-M4 | Correction about another person | state | S07 | A16,A17 |
| GP3 | REQ-M5 | Friend's correction cannot lift user's allergy | guard | S07 | A16 |
| GP4 | REQ-BG | Editing another participant | group | S15 | A20 |
| F1 | REQ-M2a | Best match first | search | S04 | A4,A7 |
| F2 | REQ-M1 | City any case | profile | S02,S12 | A5,A6 |
| F3 | REQ-ENG | Rate limit | middleware | S01 | A1,A2 |
| F4 | REQ-M1 | Parallel signup | auth | S01,S14 | A1,A2,A19 |
| RS1 | REQ-M5 | Profile allergy kept | guard | S07 | A16 |
| SIM1 | REQ-M2c | Restart-safe simulator | simulator | S10 | A13 |
| AP1 | REQ-M3 | App approval | orders | S09,S10 | A11,A12 |
| GD1 | REQ-M5 | Restriction phrasing 1 | guard | S07 | A16 |
| GD2 | REQ-M5 | Restriction phrasing 2 | guard | S07 | A16 |
| GD3 | REQ-M5 | Restriction phrasing 3 | guard | S07 | A16 |
| GD4 | REQ-M5 | Restriction phrasing 4 | guard | S07 | A16 |
| GD5 | REQ-M5 | Restriction phrasing 5 | guard | S07 | A16 |
| GD6 | REQ-M5 | Restriction phrasing 6 | guard | S07 | A16 |
| GD7 | REQ-M5 | Restriction phrasing 7 | guard | S07 | A16 |
| GD8 | REQ-M5 | Restriction phrasing 8 | guard | S07 | A16 |

UI-only cases UE1-UE24: UI_EDGE_CASE_REGISTER.md.
