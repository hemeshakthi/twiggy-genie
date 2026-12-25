# Design system
**Brand:** Twiggy, calm and clear. Deep leaf green with a warm amber accent; deliberately neither orange nor red. Wordmark in text plus a simple twig mark of our own.

| Token | Light | Dark | Contrast (light / dark) |
|---|---|---|---|
| bg | #FAF8F3 | #111814 | |
| text | #17211C | #EDF2EE | 15.57 / 15.92 |
| muted | #56635C | #A9B8AF | 5.93 / 8.73 |
| primary (with white in light, dark text in dark) | #1F6B4A | #6FCF9F | 6.44 / 9.53 |
| accent, dark text on it | #F2B441 | same | 8.96 |
| danger text | #A8322A | #FF9C93 | 6.27 / 8.95 |
| warning #6B4A00 on #FFF1CC | | | 7.18 |
| input border | #848D86 | to check | 3.22 |

**Type:** Inter, then system sans. 14 / 16 / 20 / 24 / 32; body 16. Tabular figures for prices.
**Space:** 4, 8, 12, 16, 24, 32, 48. Radius 8 (controls), 12 (cards). Grid 4 / 8 / 12 columns. Breakpoints 640, 1024.
**Components:** button (primary, secondary, quiet, danger), input, chip, stepper, card, dialog, toast, tabs, skeleton, empty state, banner.
**States:** focus 2px primary ring; hover tint; pressed darker; disabled with a reason in text.
**Motion:** 150-200 ms for drawers and feedback only; none with reduced motion.
**Accessibility:** WCAG 2.2 AA as the target, 44px targets, labelled icons, live region for cart and order updates, never colour alone.
Light theme first; dark only if time allows.
