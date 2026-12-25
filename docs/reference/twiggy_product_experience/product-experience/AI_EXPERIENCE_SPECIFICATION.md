# AI experience
**Turn:** guard, LLM intent, merge state, retrieval, SQL filter, rank, reply.
**Stream events:** `tool_start`, `tool_result`, `cards`, `text`, `clarify`, `preview`, `error`, `done`. The trace shows these events only, with counts from real results; no prompts, tokens or reasoning.

| Situation | Behaviour |
|---|---|
| Clear request | Act; show the filters applied as removable chips (profile chips are locked) |
| Ambiguous | One question with tappable answers |
| Follow-up ("second one", "make it two") | Resolve against the last shown list and cart; otherwise ask |
| Correction | Update only that field, say what changed |
| No match | Which constraint removed everything, and what could change |
| Similar dish | "You might like"; no taste or ingredient claims |
| Approval | Order button, or a clear yes while a preview is pending; edits are not approval |
| LLM down or limited | Banner; browse, cart and ordering keep working |
| Reset | Clears conversation, keeps cart and profile, voids spoken approval |

**Model limits:** it cannot set identity, price, safety or place an order.
**Voice:** push to talk, visible transcript, speech stops when the user speaks or presses, approval armed only after the read-back finishes, high-value orders need a screen tap.
**Hinglish / Tamil-English:** same intent structure; reply in the user's mix where the model can; numbers and currency read back as digits.
**Memory:** suggestion needs at least 3 similar orders (a starting rule); shown with its source; never overrides restrictions.
