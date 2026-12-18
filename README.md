# KINGDOM TOPUP — Cambodia Game Diamond Store

A production-ready Cambodian game top-up storefront and white-label agency template supporting **12 games**, **Bakong KHQR** payments, **strictly separated Manual & Auto fulfillment packages**, and dedicated **Owner/Admin Control Panels** (`/admin`).

---

## Folder Structure

```text
diamond-store/
├── app.py                  # Flask server, Bakong KHQR checkout, SQLite DB, & Admin APIs
├── catalog.py              # 12 games catalog, icons, ID/Zone validation rules
├── requirements.txt        # Python dependencies
├── .env.example            # Environment template (copy to .env)
├── memory.md               # Project decisions, architecture rules, & preferences
├── manual/                 # Package 1: Manual Fulfillment (Telegram order alerts)
│   ├── packages.py         # Packages & cost/price catalog for manual sellers
│   ├── handler.py          # Telegram notification fulfillment handler
│   └── panel.html          # Dedicated Manual Admin Panel (/admin when FULFILLMENT_MODE=manual)
├── auto/                   # Package 2: Auto API Fulfillment (Instant supplier top-up)
│   ├── packages.py         # Packages & cost/price catalog for API sellers
│   ├── handler.py          # Supplier API top-up handler + fallback alert
│   └── panel.html          # Dedicated Auto Admin Panel (/admin when FULFILLMENT_MODE=auto)
├── static/
│   ├── index.html          # Storefront homepage (12 games, search, Track Order, Terms)
│   ├── topup.html          # Universal game top-up page (ID check, packages, promo, KHQR, invoice)
│   ├── brand-kit.html      # Brand & Logo Kit showcase
│   ├── panel-core.js       # Shared Admin Panel logic (finance, games, theme, promos, alerts)
│   ├── logo-wordmark.png   # Primary AAA Game Company Logo (Angkor-Kbach Blade Crown + Cyan Diamond + KINGDOM TOPUP)
│   ├── logo.png            # Compact Symbol Icon / Favicon (Angkor-Diamond Mark)
│   ├── logo-light.svg      # Light surface logo
│   ├── logo-mono-dark.svg  # Monochrome dark logo (#18181B)
│   ├── logo-mono-light.svg # Monochrome light logo (#FFFFFF)
│   └── logo-lockup.svg     # Horizontal logo + wordmark lockup
└── data/
    └── payments.db         # SQLite database (auto-created on first run)
```

---

## Quick Start

1. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

2. **Configure environment:**
   ```powershell
   copy .env.example .env
   ```
   Edit `.env` and fill in:
   - `BAKONG_ID`, `MERCHANT_NAME`, `KUNCHHUN_API_URL`
   - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`
   - `FULFILLMENT_MODE=manual` or `FULFILLMENT_MODE=auto`
   - `SUPPLIER_API_URL` & `SUPPLIER_API_KEY` (required only for `auto` mode)
   - `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `FLASK_SECRET_KEY`

3. **Run the server:**
   ```powershell
   python app.py
   ```

4. **Open in browser:**
   - **Storefront:** `http://127.0.0.1:5000`
   - **Admin Panel:** `http://127.0.0.1:5000/admin`
   - **Brand & Logo Kit:** `http://127.0.0.1:5000/static/brand-kit.html`

---

## Key Features

### Storefront
- **12 Games Supported:** Mobile Legends, Free Fire, PUBG Mobile, Honor of Kings, Magic Chess Go Go, Roblox, Genshin Impact, Honkai: Star Rail, Valorant, Blood Strike, Call of Duty Mobile, and Delta Force.
- **Bakong KHQR Checkout:** Live QR generation with 3-second payment polling, countdown timer, QR download, and invoice receipt.
- **Order Tracking & Promo Codes:** Customers can track orders by `Transaction ID` (`TRX...`) or `Player ID`, and apply discount codes at checkout.
- **Error / Delay / Crash Alerts:** Clear customer popups (`customerAlertModal`) with Transaction ID and one-click Telegram Support link if a payment or API call delays or fails.

### Dedicated Admin Panel (`/admin`)
Each fulfillment mode (`manual` or `auto`) serves its own panel:
- **Finance & Profit Tracking:** Money In (Revenue), Money Out (Cost + Expenses), Net Profit, 14-day daily breakdown, custom expense logging, and CSV export.
- **Game & Package Manager:** Enable/disable games, move game cards up/down, and edit package selling prices & costs live.
- **White-Label Branding & Layout:** Change store name, logo URL, support Telegram URL, grid columns (`2`/`3`/`4`), banner visibility, and colors.
- **Operations & Alerts:** Order search, promo code CRUD, Test Telegram button, Admin password change, and live popups for delayed or errored orders.

---

## Brand Identity (`KINGDOM TOPUP`)

- **Palette:** Deep Royal Navy `#0B1120` | Card `#131C31` | Royal Blue `#2563EB` | Crimson Red `#DC2626` | Vivid Yellow `#FACC15` | Diamond Cyan `#06B6D4` | White `#FFFFFF`
- **Typography:** `Chakra Petch` (Gaming Display Headings) + `Plus Jakarta Sans` (UI/Numbers) + `Kantumruy Pro` (Khmer)
- **Logo Concept:** Crisp 2-tone Red Shield (`#DC2626` / `#B91C1C`) + White `K` + symmetrical **Khmer Kbach Lotus Crown** (`#FACC15`) icon (`static/logo.svg`) paired with `KINGDOM TOPUP` vector lockup (`static/logo-lockup.svg` / `static/logo-light.svg`).
