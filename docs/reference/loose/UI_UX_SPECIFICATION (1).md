# Screens
Every screen: skeleton while loading, inline error with Retry, offline banner that disables writes, one-column layout at 360px.

| ID | Screen | Main components | Empty state | Desktop |
|---|---|---|---|---|
| S01 | Login / signup | form | - | centred card |
| S02 | Setup | city, diet, allergen chips, budget | - | same |
| S03 | Home | address bar, search, cuisine chips, meal-time row, usual, restaurants | Unsupported city | 3-column cards |
| S04 | Search | input, filter sheet, sort, result list | "Nothing fits" + active filters + remove soft one | filters in sidebar |
| S05 | Restaurant | header (rating, hours, ETA), category chips, menu search, dish cards | "No dish here fits your restrictions" | categories left |
| S06 | Dish detail (dialog) | price, size variants, diet mark, allergens, add, alternatives | - | centred |
| S07 | Genie | restriction chips, messages, cards, trace, composer, mic | 3 example prompts | chat plus cart rail |
| S08 | Cart | lines, stepper, remove, total, budget meter, warnings | Link to search and Genie | right rail |
| S09 | Preview | restaurant, lines, total, ETA basis, address, warning, timer, Order button | - | centred |
| S10 | Order success and tracking | timeline, simulation label, cancel | - | same |
| S11 | Order history | list, reorder | "No orders yet" | table-like list |
| S12 | Profile | restrictions, addresses, budget, preferences, logout | - | two columns |
| S13 | Memory | learned items, source, delete | "Nothing learned yet" | same |
| S14 | Connect assistant | MCP URL, create/revoke token, steps | - | same |
| S15 | Group | members, restrictions, lines by person, owner actions | Invite link | members sidebar |

Dish card: name, restaurant, price, rating, ETA, spice level, diet mark with text, allergen list or "none declared", Add or blocked reason.

## Wireframes
```
S07 mobile                     S09 preview
+--------------------------+   +--------------------------+
| Genie   [veg][no peanut] |   | Sweet Kitchen 36         |
| you: spicy under 300     |   | 1 x Dish          Rs 228 |
| > searching menus  done  |   | Total             Rs 228 |
| [Dish  Rs228  34 min Add]|   | About 34 min (city-centre|
| [Dish  Rs272  41 min Add]|   | estimate)                |
| Cart 1 · Rs228  [Review] |   | ! Cross-contact unknown  |
| [ type a message   ][mic]|   | expires in 4:59          |
+--------------------------+   | [Order now]   [Back]     |
                               +--------------------------+
S05 restaurant                 S15 group
+--------------------------+   +--------------------------+
| Name  4.8  open          |   | Office lunch  ends 13:00 |
| [Mains][Rice][Dessert]   |   | Asha (no dairy)    Rs210 |
| [search this menu      ] |   | Ravi (Jain)        Rs286 |
| Dish  veg  dairy  [Add]  |   | [copy invite link]       |
| Dish  non-veg  blocked   |   | [Preview order] (owner)  |
+--------------------------+   +--------------------------+
```
