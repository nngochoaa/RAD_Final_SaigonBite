"""Views (HTML) - Landing page. Markup lives in templates/landing.html."""

from __future__ import annotations

from typing import Dict

from infrastructure.web.templates import render
from modules.auth.navigation import page_context

# Free-licence food photos (Unsplash, hot-linked as its licence asks): one per seeded dish, else one per brand.
# shortcut: menu items have no image column, so new dishes get their brand's (or a generic) photo;
# add an image_url column when admins can upload pictures.
UNSPLASH = "https://images.unsplash.com/photo-{}?auto=format&fit=crop&q=70"
DISH_PHOTOS = {
    "item-pho-bo": "1582878826629-29b7ad1cdc43",
    "item-pho-ga": "1790777270847-8ced181c8af9",
    "item-com-suon": "1766050587783-1c90751275dd",
    "item-com-ga": "1762305193367-91e072e47c3f",
    "item-bun-bo": "1597345637412-9fd611e758f3",
    "item-bun-cha": "1763703544688-2ac7839b0659",
    "item-banh-mi": "1600454309261-3dc9b7597637",
    "item-tra-da": "1777828831189-333dd10e5970",
}
BRAND_PHOTOS = {
    "brand-pho": DISH_PHOTOS["item-pho-bo"],
    "brand-comtam": DISH_PHOTOS["item-com-suon"],
    "brand-bunbo": DISH_PHOTOS["item-bun-bo"],
    "brand-banhmi": DISH_PHOTOS["item-banh-mi"],
}
PHOTOS = {
    "hero": "1766050586763-723571af4dde",
    "spread": "1788927731692-9bd4b4ae861a",
    "street": "1778057522012-0071acdce1dc",
}


class LandingView:
    def render(self, data: Dict) -> str:
        def photo(dish: Dict) -> str:
            return UNSPLASH.format(DISH_PHOTOS.get(dish["menu_item_id"]) or BRAND_PHOTOS.get(dish["brand_id"], PHOTOS["spread"]))

        return render("dashboard/landing.html", data=data, photo=photo,
                      photos={k: UNSPLASH.format(v) for k, v in PHOTOS.items()}, **page_context(None))
