# User journeys
| ID | Journey | Steps | Recovery |
|---|---|---|---|
| J0 | First run | Sign up, choose city, diet, allergens, budget | Unsupported city: list six cities |
| J1 | Browse | Home, search, restaurant, menu, add, cart, preview, approve | Closed: show alternatives |
| J2 | Chat | Ask, one question if needed, cards, add, preview, yes or button | No match: say why, offer a soft change |
| J3 | Track | Success, timeline, history, cancel while eligible | Stream lost: refetch state |
| J4 | Restrictions | Profile, edit, review, save; open preview revoked | Save fails: old values stay, shown as such |
| J5 | Voice | Hold mic, transcript, send, read-back, confirm | Unclear: ask again; type instead |
| J6 | Group | Create, share link, join with restrictions, add, owner previews, approves | Late edit: owner previews again |
| J7 | Reorder | "My usual", recheck, preview, approve | Item blocked now: explain |
| J8 | Price or cart changed | Approve gets CONFIRMATION_STALE, show difference, preview again | Never auto-approve |
| J9 | Response lost | Approve times out, fetch orders, show the existing order | Retry returns same order_id |
