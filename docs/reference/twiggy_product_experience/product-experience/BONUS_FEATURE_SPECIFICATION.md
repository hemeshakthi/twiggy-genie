# Bonus features
| Feature | Contract | Errors and edge cases | Acceptance |
|---|---|---|---|
| Voice | browser speech to text, then A16 | denied mic, unsupported browser, noise, lost "not", wrong number | V1-V4 pass on each browser claimed |
| Hinglish | A16 | unknown word asks; negation kept | Q3, Q4 |
| Group | A20: invite (random, expiring), members with own diet and allergens, lines by member, owner preview and approval, deadline | owner gone: expires; removed member denied; late edit revokes preview; one restaurant | G1-G6, GP1, GP4, two devices live |
| Time and weather | A21: IST meal period from curator tags; weather if the API answers | stale or down: time only, say so | P4, EV5 |
| Memory | A18, usual from real orders | dish now blocked, one-off order | P5, E6, E7, E9 |

**Extras worth considering:** budget split across group members (no payment), saved meal combinations, restaurant comparison from real fields (price, rating, ETA).
