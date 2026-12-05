# Shop refresh

Builds `shop.json` for the app from your Impact catalog, once a day.

1. This folder is its own small public GitHub repo (`hoopstub-shop`). Turn on GitHub Pages for the `docs/` folder on the main branch.
2. In the repo's Settings, Secrets, add `IMPACT_ACCOUNT_SID` and `IMPACT_AUTH_TOKEN` (Impact: Account Settings, API). Never commit them or paste them into the app.
3. Run the workflow once by hand. It writes `docs/shop.json`.
4. Put the public address of `shop.json` into `ShopStore.feedURL` in `HoopStub/ShopView.swift`.

Test without the network: `python3 refresh_shop.py --sample sample_response.json --out test.json`

Field names (Name, Url, ImageUrl, CurrentPrice, OriginalPrice, Currency, StockAvailability, CampaignName) come from Impact's published Partner Catalogs API docs. They have not been checked against a live response from your account.
