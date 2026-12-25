# Feature catalogue
P0 needed to submit, P1 good-to-have and cheap bonus, P2 later. "Data" says whether the dataset or our backend can support it.

| Feature | Type | Priority | Depends on | Data | Status |
|---|---|---|---|---|---|
| Signup, login, profile, restrictions | Mandatory | P0 | - | Yes | Partial |
| Dish and restaurant search, menus | Mandatory | P0 | - | Yes | Partial |
| Cart, preview, order, cancel, tracking | Mandatory | P0 | profile | Simulated fulfilment | Not started |
| MCP, 8 tools | Mandatory | P0 | cart, orders | Yes | Not started |
| Genie chat, clarification, confirmation | Mandatory | P0 | MCP, LLM key | Yes | Not started |
| Evals and docs | Mandatory | P0 | Genie | Yes | Not started |
| Streaming and tool trace | Good | P1 | Genie | Yes | Not started |
| Live tracking | Good | P1 | simulator | Simulated | Not started |
| Preference memory, "usual" | Good | P1 | orders | Our history only | Not started |
| Hinglish | Bonus | P1 | Genie | Partial aliases | Aliases only |
| Voice | Bonus | P1 | Genie | Browser dependent | Not started |
| Time and weather | Bonus | P2 | ontology, weather API | Time yes, weather external | Not started |
| Group order | Bonus | P2 | cart | Yes, new tables | Not started |
| Favourites, recent searches | Extra | P2 | profile | New table | Not started |
| Budget split, saved meals, restaurant comparison | Extra | P2 | cart | Yes | Proposed |
| In-app order notices | Extra | P2 | tracking | Yes | Proposed |
| App approval, ChatGPT OAuth | Extra | P2 | MCP | Yes | Not started |

**Not supported:** photos, ingredients, nutrition, add-ons, portions, popularity, offers, fees, payment, riders, maps, per-dish stock from a restaurant, push notifications, customer support.
