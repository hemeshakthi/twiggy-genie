# Twiggy Design System (Living Token & Component Spec)

---

## 1. Brand Identity & Color Tokens (WCAG 2.2 AA Verified)

- **Identity:** **Twiggy** — calm, crisp Indian food commerce. Original leaf-twig SVG mark + geometric sans wordmark (distinct from Swiggy orange/Zomato red).
- **Light Mode (Primary Ship Target):**

| Token | Hex | Usage | Contrast vs Surface |
|---|---|---|---|
| `--bg-canvas` | `#FAF8F3` | App background (warm cream) | - |
| `--bg-surface` | `#FFFFFF` | Cards, drawers, modals | - |
| `--bg-subtle` | `#F1EFE8` | Skeletons, secondary chips, table headers | - |
| `--text-primary` | `#17211C` | Headings, dish titles, prices | `15.57:1` on `#FAF8F3` |
| `--text-muted` | `#56635C` | Metadata, ETA basis, secondary copy | `5.93:1` on `#FAF8F3` |
| `--primary` | `#1F6B4A` | Primary buttons, active tabs, trust badges (`#FFFFFF` text) | `6.44:1` |
| `--primary-hover` | `#18543A` | Hover/pressed state | `8.5+:1` |
| `--accent` | `#F2B441` | Highlights, amber badges (`#17211C` text only) | `8.96:1` |
| `--danger` | `#A8322A` | Blocked allergens, destructive confirm, error text | `6.27:1` |
| `--danger-bg` | `#FDF1F0` | Error banner / blocked card tint | - |
| `--warning-text` | `#6B4A00` | Cross-contact, over-budget, simulated-tracking notice | `7.18:1` on `#FFF1CC` |
| `--warning-bg` | `#FFF1CC` | Warning pill/banner background | - |
| `--border` | `#D7DDD9` | Hairline card dividers | - |
| `--border-input` | `#6E7872` | Form inputs (meets >=3:1 UI component contrast) | `4.1+:1` |

*(Dark mode tokens `#111814` / `#EDF2EE` / `#6FCF9F` are deferred until all `S01–S21` light-mode screens pass accessibility and Playwright verification.)*

---

## 2. Typography, Spacing & Elevation

- **Font stack:** `'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif`.
- **Scale:** `12px` (micro labels/badges), `14px` (meta, chips, secondary), `16px` (body & form inputs — prevents iOS zoom), `20px` (card/section titles), `24px` (page headers), `32px` (hero/empty headlines).
- **Tabular numbers:** Apply `font-variant-numeric: tabular-nums` on every price (`₹228`), ETA (`34 min`), countdown timer (`04:59`), and rating (`4.7`).
- **Spacing rhythm:** `4, 8, 12, 16, 24, 32, 48` px.
- **Radii:** `8px` controls/inputs/buttons, `12px` cards/modals, `9999px` filter chips & pills.
- **Focus & Motion:** Visible `2px solid #1F6B4A` focus ring with `2px` offset (`:focus-visible`); minimum `44×44px` touch targets on all interactive buttons/tabs; `150–200ms` transitions disabled automatically under `@media (prefers-reduced-motion: reduce)`.

---

## 3. Core Component Primitives (Tailwind + Radix UI + Lucide Icons)

1. **`DishImage`**: Fixed `aspect-[4/3]` (cards/detail) or `aspect-square` (cart/checkout/history thumbnails), `loading="lazy"` below fold, explicit dimensions (zero CLS), `alt="Illustrative photo of <Concept>"`, graceful `onError` swap to a clean neutral dish-name monogram placeholder.
2. **`DietBadge` (Never color alone)**:
   - `veg`: green square-dot icon + `"Veg"`
   - `jain`: green leaf/dot icon + `"Jain"`
   - `eggetarian` / `egg`: amber triangle/egg icon + `"Egg"`
   - `nonveg`: crimson triangle icon + `"Non-Veg"`
3. **`AllergenPills`**: Renders declared allergens cleanly (e.g. `Contains: Peanut, Dairy`) or `"No declared allergens (cross-contact unknown)"` — never `"Allergen-free"`.
4. **`DishCard` Variants**: Discovery (4:3 photo + restaurant + price + ETA + spice + Add/Blocked), Menu (grouped under restaurant), Genie Card (inline in stream with quick Add), Cart/History Compact (square thumb + stepper).
5. **`RestaurantCard`**: Neutral branded/category header banner (no fake venue photos), name, rating (or `"Not provided"`), cuisine, ETA (`~X min`), `open_hours`, open/closed pill, Compare toggle.
6. **`TraceTimeline`**: Collapsible audit drawer in Genie showing real `tool_start`/`tool_result` steps with verified counts.
7. **`OrderTimeline`**: Vertical 5-step status bar with IST timestamps and `"Simulated order progression"` badge.
8. **Accessible Primitives:** Radix `Dialog`, `Tabs`, `Toast`, `Tooltip`, plus `aria-live="polite"` region for cart count and order-status announcements.
