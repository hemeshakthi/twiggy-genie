# Decisions
| Decision | Alternative | Reason | Trade-off |
|---|---|---|---|
| React, Vite, one service | Next.js | one deploy, no server rendering needed | weaker first paint |
| Radix + Tailwind, own tokens | full component kit | accessible, not generic | more assembly |
| Own chat UI | assistant-ui | custom commerce cards, easy to explain | more code |
| Server state via React Query, little local state | global store | server owns the cart | refetching |
| Cookie auth on web | token in localStorage | safer against script theft | needs CSRF protection |
| No photos; typographic cards | stock images | data has none | plainer look |
| Timeline, no map | fake map | honesty | less visual |

**Need your approval:** (1) ship the submission minimum first; (2) green and amber identity; (3) cookie auth for web.
