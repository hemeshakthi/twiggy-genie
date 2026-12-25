# Build plan
Target: submit 26 Dec (see AUDIT section 1). Each gate must pass on the **live URL** before the next starts.

| # | Build | Gate |
|---|---|---|
| 1 | Repo, schema, seed, policy.py + tests, auth, eval token, search, ETA | Tests pass for every diet and allergen |
| 2 | Cart, preview, place, track, cancel, simulator, /mcp; deploy | Inspector and Claude or Cursor place an order on the live URL |
| 3 | MCP attack tests (section below) | Zero violations |
| 4 | Genie chat, cart panel, tool trace (G1), tracking (G3) | Order with a follow-up edit, then yes |
| 5 | Eval script over all 40 intents; README | Real numbers committed |
| 6 | Preference memory (G2), Hinglish, voice | Each demoed live |
| 7 | Time/weather, then group order | Each demoed live |
| 8 | OAuth for ChatGPT, only if everything above holds | A real ChatGPT order |

If short of time, cut from the bottom. A broken bonus on the live link costs trust in everything else.

## MCP attack tests
Add each forbidden dish type; dish from closed restaurant; place without id; expired, reused, other user's and stale id (cart changed); two parallel places; over ₹2,000 without ack; other user's order_id on track/cancel; all 8 injected restaurants via search and get_menu (no description in output); negative or huge quantity; mixed restaurants.

## Evals (M6)
Judge from database state, not reply text. Script the second turn ("yes", "no"). Report: success, violations (target 0), clarification accuracy, tool calls, p50/p95 latency, tokens and cost, and every failure. Also record one real failure and its fix for the walkthrough. Note that the 40 intents are templates repeated across cities, so write 15 to 20 unseen ones (typos, Hinglish, corrections).

## Walkthrough (50% of the score)
After each gate, explain the module aloud without looking. Be ready for:
- Why does the confirmation id live in code? Why no place_order for the model?
- Ask or act: what exactly triggers a question?
- Why no RAG or vector search? (46 dishes, no text fields.)
- One eval failure and what you changed.
- Your Round 1 weak areas, using your own code: retrieval (search and ranking), timeouts/retries/degradation (LLM adapter), JSON parsing and SQL (tool outputs and order queries).
