# Open-source research
Licence and latest release read from the npm and PyPI registries on 25 Dec 2026. **Code quality, security and test coverage were not audited**, and GitHub rate limits stopped repository inspection. Nothing is copied from any app repository.

| Feature | Candidate | Version | Released | Licence | Decision |
|---|---|---|---|---|---|
| UI base | [react](https://www.npmjs.com/package/react) + [vite](https://www.npmjs.com/package/vite) | 19.3.1 / 8.4.6 | Oct / Dec 2026 | MIT | Use |
| Routing | [react-router](https://www.npmjs.com/package/react-router) | 8.5.5 | Dec 2026 | MIT | Use |
| Server state | [@tanstack/react-query](https://www.npmjs.com/package/@tanstack/react-query) | 5.108.9 | Dec 2026 | MIT | Use |
| Accessible parts | [radix-ui](https://www.npmjs.com/package/radix-ui) | 1.9.1 | Dec 2026 | MIT | Use for dialog, tabs, toast |
| Styling | [tailwindcss](https://www.npmjs.com/package/tailwindcss) | 4.3.5 | Nov 2026 | MIT | Use with our tokens |
| Icons | [lucide-react](https://www.npmjs.com/package/lucide-react) | 1.96.0 | Dec 2026 | ISC | Use |
| Autocomplete | [downshift](https://www.npmjs.com/package/downshift) | 9.6.0 | Dec 2026 | MIT | Use if suggestions ship |
| Drawer | [vaul](https://www.npmjs.com/package/vaul) | 1.1.2 | Dec 2024 | MIT | Skip; Radix dialog is enough |
| Stream parsing | [eventsource-parser](https://www.npmjs.com/package/eventsource-parser) | 4.1.3 | Oct 2026 | MIT | Use with fetch |
| Stream client | [@microsoft/fetch-event-source](https://www.npmjs.com/package/@microsoft/fetch-event-source) | 2.0.1 | 2021 | MIT | Reject: stale |
| Chat UI | [@assistant-ui/react](https://www.npmjs.com/package/@assistant-ui/react) | 0.16.0 | Dec 2026 | MIT | Build our own: pre-1.0 and our cards are custom |
| Forms | react-hook-form, zod | 7.94.0 / 4.6.7 | 2026 | MIT | Use |
| API types | openapi-typescript | 7.13.0 | Feb 2026 | MIT | Generate from FastAPI |
| Voice | [react-speech-recognition](https://www.npmjs.com/package/react-speech-recognition) | 4.0.1 | Apr 2025 | MIT | Write a small wrapper over the browser API |
| Voice pipeline | pipecat-ai | 1.19.0 | Dec 2026 | BSD-2 | Too large for this scope |
| MCP | [mcp](https://pypi.org/project/mcp/) | 2.4.1 | Dec 2026 | MIT | Use |
| Agent | langgraph | 1.3.6 | Dec 2026 | MIT | Own small loop: easier to explain |
| Fuzzy search | rapidfuzz | 4.0.1 | Dec 2026 | MIT | Not needed; pg_trgm is in use |
| Database | psycopg | 3.3.11 | Dec 2026 | LGPL-3.0 | In use as an unmodified dependency |
| Tests | Playwright, Vitest, Testing Library, msw | current | 2026 | Apache-2.0 / MIT | msw in component tests only, never production |
| Accessibility tests | @axe-core/playwright | 4.14.1 | Nov 2026 | MPL-2.0 | Test dependency only |

Own implementation: restrictions, cart, confirmation, orders, group carts, memory, ontology, recommendations. These carry the safety rules.

Weather: [Open-Meteo](https://open-meteo.com) is the candidate; check its terms before use. Not researched: food-commerce frontends, group-order repos, Indian-language NLP, academic work.
