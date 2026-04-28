# Price Tracker

A full-stack price tracker built at the GSU Claude Code workshop. Paste a product URL, headless Chromium scrapes the price, SQLite stores history, and Recharts draws the line chart.

## Stack

- **Frontend:** Next.js 16 + TypeScript + Tailwind + Recharts (deployed to Vercel)
- **Backend:** FastAPI (Python 3.11+) managed with `uv`
- **Scraper:** Playwright headless Chromium
- **Storage:** SQLite (local file)

## Running Locally

### Backend

```bash
cd backend
uv sync
uv run playwright install chromium
uv run uvicorn app.main:app --reload
```

Backend runs at `http://localhost:8000`.

### Frontend

```bash
cd frontend
pnpm install
pnpm dev
```

Frontend runs at `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` to point at the backend (default: `http://localhost:8000`).

## API

| Method | Path | Description |
|--------|------|-------------|
| POST | `/items` | Track a new URL (scrapes immediately) |
| GET | `/items` | List all tracked items with latest price |
| GET | `/items/{id}/history` | Full price history for charting |
| POST | `/items/{id}/refresh` | Re-scrape and add a new price point |
| POST | `/refresh-all` | Re-scrape all tracked items |

## Supported Sites

The scraper has site-specific CSS selectors for:

- **Amazon** — works reliably
- **Best Buy** — selectors confirmed via Playwright MCP, but Akamai CDN blocks headless requests (common limitation)
- **Walmart**, **Target** — fallback selectors included

For unsupported sites the scraper falls back to `og:price:amount` meta tags and a currency-regex DOM scan.

## Notes

- The backend runs locally only — only the frontend is deployed to Vercel
- Bot detection on major retailers (Best Buy, Walmart) may prevent scraping in headless mode; Amazon works most reliably
