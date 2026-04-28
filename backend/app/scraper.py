import re
import logging
from dataclasses import dataclass
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError

logger = logging.getLogger(__name__)

CURRENCY_RE = re.compile(r"[\$\€\£\¥]?\s*\d{1,6}(?:[,\.]\d{3})*(?:[,\.]\d{2})?")
# Stricter version used for fallback scanning: requires a leading currency symbol
PRICE_RE = re.compile(r"[\$\€\£\¥]\s*\d{1,6}(?:[,\.]\d{3})*(?:[,\.]\d{2})?")

# Site-specific selectors discovered via Playwright MCP inspection
SITE_SELECTORS: dict[str, list[str]] = {
    "amazon.com": [
        # Confirmed via Playwright MCP inspection on 2026-04-27
        "#corePriceDisplay_desktop_feature_div .a-price .a-offscreen",
        "#apex_desktop .a-price .a-offscreen",
        ".priceToPay .a-price-whole",
        "#priceblock_ourprice",
        "#priceblock_dealprice",
        ".a-price .a-offscreen",
        "span.a-size-base.a-color-price",
    ],
    "bestbuy.com": [
        # Confirmed via Playwright MCP inspection on 2026-04-27
        "[data-testid='price-block-customer-price'] span.sr-only",
        "[data-testid='customer-price'] span.sr-only",
        ".priceView-customer-price span[aria-hidden='true']",
        ".priceView-hero-price span:first-child",
    ],
    "walmart.com": [
        "[itemprop='price']",
        ".price-characteristic",
        "[data-automation='buybox-price']",
    ],
    "target.com": [
        "[data-test='product-price']",
        ".h-text-bs",
    ],
}


@dataclass
class ScrapeResult:
    title: str
    image_url: str
    price: float | None
    price_text: str
    error: str | None = None


def _parse_price(text: str) -> float | None:
    clean = re.sub(r"[^\d\.]", "", text.replace(",", ""))
    try:
        return float(clean) if clean else None
    except ValueError:
        return None


def _get_selectors_for_url(url: str) -> list[str]:
    for domain, selectors in SITE_SELECTORS.items():
        if domain in url:
            return selectors
    return []


async def scrape_product(url: str) -> ScrapeResult:
    async with async_playwright() as p:
        # --disable-http2 forces HTTP/1.1, bypassing the HTTP/2 SETTINGS-frame
        # fingerprint that Akamai (Best Buy's CDN) uses to detect headless Chromium
        # and respond with ERR_HTTP2_PROTOCOL_ERROR.
        # --disable-blink-features=AutomationControlled removes the navigator.webdriver
        # flag that bot-detection scripts read.
        # Use system Chrome when available — it has a legitimate TLS fingerprint
        # that passes Akamai/Cloudflare bot detection. Fall back to bundled Chromium.
        browser = await p.chromium.launch(
            headless=True,
            channel="chrome",
            args=[
                "--disable-http2",
                "--disable-blink-features=AutomationControlled",
            ],
        )
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
            # Provide realistic Accept-* headers that a real browser sends;
            # missing or wrong values are another bot-detection signal.
            extra_http_headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Accept": (
                    "text/html,application/xhtml+xml,application/xml;"
                    "q=0.9,image/avif,image/webp,image/apng,*/*;"
                    "q=0.8,application/signed-exchange;v=b3;q=0.7"
                ),
            },
        )
        # Mask the automation property at the JS level as a second layer of defence.
        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        page = await context.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            await page.wait_for_timeout(2000)

            # Use JS evaluation to grab all meta/title data at once without waiting
            meta = await page.evaluate("""() => ({
                title: document.title,
                ogTitle: document.querySelector('meta[property="og:title"]')?.content ?? null,
                ogImage: document.querySelector('meta[property="og:image"]')?.content ?? null,
                ogPrice: document.querySelector('meta[property="og:price:amount"]')?.content
                      ?? document.querySelector('meta[property="product:price:amount"]')?.content
                      ?? null,
                h1: document.querySelector('h1')?.textContent?.trim() ?? null,
                // Amazon-specific product title
                productTitle: document.querySelector('#productTitle')?.textContent?.trim() ?? null,
                firstImg: document.querySelector('img[src]')?.src ?? null,
                // Amazon product image
                landingImage: document.querySelector('#landingImage')?.src ?? null,
            })""")

            title = meta.get("ogTitle") or meta.get("productTitle") or meta.get("h1") or meta.get("title") or ""
            image_url = meta.get("ogImage") or meta.get("landingImage") or meta.get("firstImg") or ""

            # Strategy 1: site-specific selectors
            price_text = ""
            for selector in _get_selectors_for_url(url):
                try:
                    el = await page.query_selector(selector)
                    if el:
                        text = await el.text_content()
                        if text and CURRENCY_RE.search(text):
                            price_text = text.strip()
                            break
                except Exception:
                    continue

            # Strategy 2: og:price meta tag (already fetched above)
            if not price_text and meta.get("ogPrice"):
                price_text = meta["ogPrice"].strip()

            # Strategy 3: currency symbol + number near headings
            if not price_text:
                candidates = await page.query_selector_all("span, div, p, strong")
                for el in candidates[:200]:
                    try:
                        text = (await el.text_content() or "").strip()
                        if PRICE_RE.search(text) and len(text) < 30:
                            price_text = text
                            break
                    except Exception:
                        continue

            price = _parse_price(price_text)
            # Normalise price_text to always show a proper "$X.XX" string
            if price is not None and not PRICE_RE.search(price_text):
                price_text = f"${price:,.2f}"
            return ScrapeResult(
                title=title,
                image_url=image_url,
                price=price,
                price_text=price_text,
            )

        except PlaywrightTimeoutError as e:
            logger.error(f"Timeout scraping {url}: {e}")
            return ScrapeResult(title="", image_url="", price=None, price_text="", error=f"Timeout loading {url}")
        except Exception as e:
            logger.exception(f"Unexpected error scraping {url}")
            return ScrapeResult(title="", image_url="", price=None, price_text="", error=str(e))
        finally:
            await browser.close()
