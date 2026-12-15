# Project Memory — KINGDOM TOPUP (`diamond-store`)

> Persistent context for future sessions, client rebranding, and maintenance.

## 1. User Preferences & Communication
- **Chat Language:** Always reply to the user in **Khmer** (`tell me in khmer always`).
- **Business Goal:** The codebase serves both as the user's own live Cambodian diamond store (**KINGDOM TOPUP**) and as a **white-label agency template** to sell to clients in two separate tiers/packages (Manual vs Auto API).

## 2. Strict Architecture Rules
- **Two Strictly Separate Packages (NO Hybrid Mode):**
  - `manual/` (`packages.py`, `handler.py`, `panel.html`): For sellers without API deposit balance; fulfills orders via Telegram alerts.
  - `auto/` (`packages.py`, `handler.py`, `panel.html`): For sellers with a Supplier API balance; fulfills orders automatically via API.
  - **Rule:** Never merge these into a "Hybrid (Auto + Manual)" mode. A client buying one package gets only that mode and its own dedicated `/admin` panel.
- **Shared Admin Controller:** `static/panel-core.js` powers both `manual/panel.html` and `auto/panel.html` via mode-specific configuration.

## 3. Brand Identity & Design Decisions
- **Brand Name:** `KINGDOM TOPUP` (focused on Cambodia).
- **Visual Direction:** Real-production Cambodian Digital Commerce / Fintech — **strictly NO gaming/esports shield, NO anime, NO neon/bright pink, NO AI-looking gradients**.
- **Approved Color Palette:**
  - Background Canvas: `#F8FAFC` (Clean Off-White)
  - Card Surfaces: `#FFFFFF` with `#E2E8F0` border
  - Primary Dark / Typography / Hero Banner: `#0F172A` (Deep Slate Navy)
  - Primary Accent: `#B48327` / `#D4A843` (Muted Khmer Heritage Gold)
- **Approved Logo Concept (`static/logo.png`):**
  - Studio-grade flat 2-color (`#0F172A` Deep Slate Navy + `#C59B27` Heritage Gold on `#FFFFFF`) minimalist vector mark uniting the **3-Tower Angkor Wat** silhouette, **Khmer Kbach** negative-space curves, a bold **Upward Top-Up Chevron**, and a **classic flat-top faceted Game Top-Up Diamond** in the center.

## 4. Key Implementation & Gotchas
- **Cached Theme in SQLite (`data/payments.db`):**
  - `app.py` defines `DEFAULT_THEME`, but if a `theme` row exists in the `settings` table inside `data/payments.db`, it overrides `DEFAULT_THEME`.
  - When updating default colors/logo in `app.py`, delete `WHERE key = 'theme'` from `settings` if testing locally with an existing DB.
- **Game Catalog (`catalog.py`):**
  - All 12 games use official App Store / ImageKit icon URLs (never 2-letter SVG placeholders).
- **Client Rebranding Workflow:**
  - When onboarding a new client, keep `manual/` or `auto/` isolated per their package, swap `static/logo*.svg` (or update `logo_url` + `store_name` + colors in `/admin` or `DEFAULT_THEME`), and configure their `.env`.
- **Windows Local Server Note:**
  - On Windows, Flask (`python app.py`) must run outside the sandbox (`BypassSandbox: true`) for the user's browser on `http://127.0.0.1:5000` to reach it.
