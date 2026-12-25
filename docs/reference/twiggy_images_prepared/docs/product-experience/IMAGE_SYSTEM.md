# Twiggy Genie image system

- One illustrative image per base-dish concept (46), shared by all dataset variants. `images/manifest.json` is the source of truth.
- Image files are not part of the dataset; this pack currently has no actual photos.
- Display on home, search, restaurant menus, dish details, Genie cards, cart, checkout preview and order history.
- Use 4:3 cards and square thumbnails; reserve dimensions, lazy-load below the fold and provide alt text.
- Label detail imagery as illustrative. A photo is never evidence of ingredients, allergens, dietary suitability, portion size or restaurant-specific preparation.
- Review each image before `reviewed: true`. Keep all safety decisions in backend policy and dataset fields.
- Missing or failed image: neutral placeholder with dish name.
- Restaurant photos are not supplied. Do not present a dish collage as an actual restaurant photo.
- API integration is a separate implementation task: expose `image_url` from the manifest in menu/search/cart/order responses and test it end-to-end.
