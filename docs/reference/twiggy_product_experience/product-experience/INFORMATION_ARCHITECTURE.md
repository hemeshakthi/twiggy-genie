# Information architecture
```
/login  /signup  /setup
/                 home
/search           dishes and restaurants
/r/:id            restaurant and menu
/genie            chat
/cart             cart (drawer on desktop)
/checkout         preview and approval
/orders  /orders/:id
/profile  /profile/memory  /profile/connect (MCP setup)
/g/:invite        group join and cart
```
**Navigation.** Mobile: bottom tabs Home, Genie, Cart, Orders, Profile. Desktop from 1024px: top bar, content left, cart rail right.

**States:** signed out, needs setup, ready, has cart, awaiting approval, active order, group member, session expired.

**Context.** Cart and pending confirmation live on the server, so switching between browse and chat keeps them. Opening a dish card in chat links to `/r/:id`; returning restores the conversation. After a session expires, login returns to the same route.
