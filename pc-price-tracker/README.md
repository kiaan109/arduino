# PC Build Price Tracker

A small, fast, fully client-side website for tracking the price of your PC build's parts on Amazon.in over time.

## Why it works this way

- **pcpartpicker.com and third-party Amazon price-history sites block automated fetching** (403 on request), so this app can't auto-import your list or embed a live price-history widget.
- **Amazon doesn't offer a free price-history API**, and scraping Amazon directly violates their Terms of Service — so instead of faking numbers, this tool lets you log real prices yourself and builds a genuine history from your own checks.
- **Amazon.in prices aren't city-specific.** There's no separate "Ahmedabad price" — only delivery time/fees vary by pincode. The app is upfront about this instead of pretending otherwise.

## Features

- Editable table of parts: category, name, Amazon.in link/ASIN, price, quantity — everything inline-editable.
- **Bulk import**: paste lines copied from your PCPartPicker list (`Category: Product name` or `Category, Product name, Price`) to add many parts at once.
- **Log** button per part: saves today's price as a real history point (no fake/simulated data).
- Interactive price-history chart (SVG, no external dependencies) per part or for the total build cost.
- Auto-calculated total cost and budget comparison.
- One-click "Open on Amazon.in" link, built from a pasted URL or ASIN.
- Export/import your data as JSON for backup.
- Everything persists locally in your browser (`localStorage`) — no backend, no account.
- Light/dark theme toggle.

## Usage

Just open `index.html` in a browser — no build step, no server required.

To serve it locally:

```bash
cd pc-price-tracker
python3 -m http.server 8080
# then visit http://localhost:8080
```

1. Click **Bulk Import** and paste your PCPartPicker list (or add parts one by one with **+ Add Part**).
2. Paste each part's Amazon.in product link (or just its ASIN) into the link column.
3. Whenever you check a price on Amazon, type it into the Price column and click **Log** to save a history point.
4. Use the **Price History** section to see how any part — or your total build cost — has moved over time.
