import argparse
import json
import os
import random
import re
import time
from datetime import datetime, timezone
from urllib.parse import parse_qs, urljoin, urlparse

import requests
import yaml
from bs4 import BeautifulSoup
from urllib import robotparser

DEFAULT_TIMEOUT = 20


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def normalize_text(value):
    if value is None:
        return None
    text = " ".join(str(value).split())
    if text.lower() in ("null", "none", "nan"):
        return None
    return text if text else None


def parse_price(raw_price):
    if not raw_price:
        return None, None, None, None

    raw = normalize_text(raw_price)
    currency = None
    unit = None

    currency_map = {
        "?": "INR",
        "$": "USD",
        "?": "EUR",
        "?": "GBP",
    }
    for symbol, code in currency_map.items():
        if symbol in raw:
            currency = code
            break

    code_match = re.search(r"\b(INR|USD|EUR|GBP|AED|CNY)\b", raw)
    if code_match:
        currency = code_match.group(1)

    unit_match = re.search(r"/\s*([A-Za-z]+)", raw)
    if unit_match:
        unit = unit_match.group(1)

    numbers = re.findall(r"[0-9]+(?:[\.,][0-9]+)?", raw)
    numbers = [float(n.replace(",", "")) for n in numbers]

    if not numbers:
        return None, None, currency, unit
    if len(numbers) == 1:
        return numbers[0], numbers[0], currency, unit

    return min(numbers), max(numbers), currency, unit


def extract_jsonld(soup):
    data = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            text = script.string or script.get_text()
            if not text:
                continue
            parsed = json.loads(text)
            if isinstance(parsed, list):
                data.extend(parsed)
            else:
                data.append(parsed)
        except Exception:
            continue
    return data


def jsonld_products(jsonld_items):
    products = []
    for item in jsonld_items:
        item_type = item.get("@type") if isinstance(item, dict) else None
        if isinstance(item_type, list):
            is_product = "Product" in item_type
        else:
            is_product = item_type == "Product"
        if is_product:
            products.append(item)
    return products


def extract_indiamart_next_data(soup):
    script = soup.find("script", id="__NEXT_DATA__")
    if not script:
        return []
    try:
        data = json.loads(script.string or script.get_text())
    except Exception:
        return []

    try:
        results = data["props"]["pageProps"]["searchResponse"]["results"]
    except Exception:
        return []

    items = []
    for result in results:
        more_results = result.get("more_results") or []
        if not isinstance(more_results, list):
            continue
        for item in more_results:
            if not isinstance(item, dict):
                continue
            items.append(item)
    return items


def map_indiamart_item(item):
    title = item.get("title")
    url = item.get("title_url") or item.get("desktop_title_url")
    company = item.get("companyname")
    city = item.get("city")
    state = item.get("state")
    location = None
    if city and state:
        location = f"{city}, {state}"
    elif city:
        location = city
    elif state:
        location = state

    price = item.get("itemprice")
    currency = item.get("itemcurrency")
    raw_price = None
    if price is not None:
        raw_price = f"{currency or ''} {price}".strip()

    image_url = item.get("large_image") or item.get("image")

    return {
        "name": normalize_text(title),
        "raw_price": normalize_text(raw_price),
        "supplier": normalize_text(company),
        "location": normalize_text(location),
        "image_url": normalize_text(image_url),
        "url": normalize_text(url),
        "description": normalize_text(item.get("smalldesc") or item.get("bl_product_name")),
    }


def extract_product_from_jsonld(item, page_url):
    offers = item.get("offers", {}) if isinstance(item, dict) else {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}

    price = offers.get("price")
    currency = offers.get("priceCurrency")

    raw_price = None
    if price is not None:
        raw_price = f"{currency or ''} {price}".strip()

    price_min, price_max, currency2, unit = parse_price(raw_price)

    brand = item.get("brand")
    if isinstance(brand, dict):
        brand = brand.get("name")

    return {
        "name": normalize_text(item.get("name")),
        "sku": normalize_text(item.get("sku")),
        "brand": normalize_text(brand),
        "description": normalize_text(item.get("description")),
        "image_url": normalize_text(item.get("image")),
        "url": normalize_text(item.get("url") or page_url),
        "raw_price": normalize_text(raw_price),
        "price_min": price_min,
        "price_max": price_max,
        "currency": currency or currency2,
        "unit": unit,
    }


def extract_from_card(card, field_map, base_url):
    data = {}
    for field, rule in field_map.items():
        selector = rule.get("selector")
        attr = rule.get("attr", "text")
        node = card.select_one(selector) if selector else None
        if not node:
            data[field] = None
            continue
        if attr == "text":
            value = node.get_text()
        else:
            value = node.get(attr)
        if field == "url" and value:
            value = resolve_url(base_url, value)
        data[field] = normalize_text(value)
    return data


def resolve_url(base_url, href):
    if not href:
        return None
    if href.startswith("http") or href.startswith("file://"):
        return href
    return urljoin(base_url, href)


def is_same_domain(base_url, candidate):
    if candidate.startswith("file://"):
        return True
    base = urlparse(base_url)
    cand = urlparse(candidate)
    return base.netloc == cand.netloc


def fetch_url(session, url, timeout=DEFAULT_TIMEOUT):
    if url.startswith("file://"):
        path = url.replace("file:///", "").replace("/", os.sep)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    for attempt in range(3):
        try:
            resp = session.get(url, timeout=timeout)
            if resp.status_code >= 400:
                return None
            return resp.text
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    return None


def read_robots_txt(session, base_url, user_agent):
    robots_url = urljoin(base_url, "/robots.txt")
    rp = robotparser.RobotFileParser(robots_url)
    try:
        rp.read()
    except Exception:
        pass

    crawl_delay = None
    try:
        resp = session.get(robots_url, timeout=10)
        if resp.status_code < 400:
            crawl_delay = parse_crawl_delay(resp.text, user_agent)
    except Exception:
        pass

    return rp, crawl_delay


def parse_crawl_delay(robots_txt, user_agent):
    ua = user_agent.lower()
    current_agent = None
    delay = None
    for line in robots_txt.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.lower().startswith("user-agent"):
            current_agent = line.split(":", 1)[1].strip().lower()
        if line.lower().startswith("crawl-delay") and current_agent in ("*", ua):
            try:
                delay = float(line.split(":", 1)[1].strip())
            except Exception:
                continue
    return delay


def ensure_output_dir(path):
    outdir = os.path.dirname(path)
    if outdir and not os.path.exists(outdir):
        os.makedirs(outdir, exist_ok=True)


def write_jsonl(path, records):
    ensure_output_dir(path)
    with open(path, "a", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=True) + "\n")


def main():
    parser = argparse.ArgumentParser(description="B2B Marketplace Collector")
    parser.add_argument("--site", required=True, help="Site profile name from config/sites.yaml")
    parser.add_argument("--config", default="config/sites.yaml")
    parser.add_argument("--max-pages", type=int, default=30)
    parser.add_argument("--max-products", type=int, default=200)
    parser.add_argument("--output", default="data/output/products.jsonl")
    parser.add_argument("--respect-robots", action="store_true", default=True)
    parser.add_argument("--no-respect-robots", dest="respect_robots", action="store_false")
    parser.add_argument("--min-delay", type=float, default=1.0)
    parser.add_argument("--max-delay", type=float, default=3.0)
    parser.add_argument("--user-agent", default="Mozilla/5.0 (compatible; B2BCollector/1.0; +https://example.com)")
    parser.add_argument("--category", default=None)

    args = parser.parse_args()

    cfg = load_config(args.config)
    if args.site not in cfg:
        raise SystemExit(f"Unknown site profile: {args.site}")

    site = cfg[args.site]
    base_url = site.get("base_url", "")
    seed_urls = site.get("seed_urls", [])
    product_link_selectors = site.get("product_link_selectors", [])
    pagination_selectors = site.get("pagination_selectors", [])
    product_card_selector = site.get("product_card_selector")
    product_fields = site.get("product_fields", {})

    category = args.category
    if not category:
        categories = site.get("categories", [])
        category = categories[0] if categories else None

    session = requests.Session()
    session.headers.update({"User-Agent": args.user_agent})

    rp = None
    crawl_delay = None
    if args.respect_robots and base_url.startswith("http"):
        rp, crawl_delay = read_robots_txt(session, base_url, args.user_agent)

    queue = list(seed_urls)
    visited = set()
    product_seen = set()
    products = []

    pages_crawled = 0

    while queue and pages_crawled < args.max_pages and len(product_seen) < args.max_products:
        url = queue.pop(0)
        if url in visited:
            continue
        visited.add(url)

        # Derive category per page if possible (e.g., ss= query param)
        page_category = category
        try:
            parsed = urlparse(url)
            q = parse_qs(parsed.query)
            if "ss" in q and q["ss"]:
                page_category = q["ss"][0]
        except Exception:
            page_category = category

        if args.respect_robots and rp and base_url.startswith("http"):
            try:
                if not rp.can_fetch(args.user_agent, url):
                    continue
            except Exception:
                pass

        html = fetch_url(session, url)
        pages_crawled += 1
        if not html:
            continue

        soup = BeautifulSoup(html, "lxml")

        # Extract product cards on listing pages
        if product_card_selector:
            for card in soup.select(product_card_selector):
                item = extract_from_card(card, product_fields, base_url)
                item.update({
                    "source": site.get("name"),
                    "category": page_category,
                    "scraped_at": datetime.now(timezone.utc).isoformat(),
                    "source_url": url,
                })
                if item.get("raw_price"):
                    price_min, price_max, currency, unit = parse_price(item.get("raw_price"))
                    item["price_min"] = price_min
                    item["price_max"] = price_max
                    item["currency"] = currency
                    item["unit"] = unit
                else:
                    item.setdefault("price_min", None)
                    item.setdefault("price_max", None)
                    item.setdefault("currency", None)
                    item.setdefault("unit", None)

                product_url = item.get("url") or item.get("source_url")
                if product_url and product_url not in product_seen:
                    products.append(item)
                    product_seen.add(product_url)

        # IndiaMART: parse Next.js payload for results
        if "indiamart.com" in base_url or "indiamart.com" in url:
            for entry in extract_indiamart_next_data(soup):
                item = map_indiamart_item(entry)
                item.update({
                    "source": site.get("name"),
                    "category": page_category,
                    "scraped_at": datetime.now(timezone.utc).isoformat(),
                    "source_url": url,
                })
                if item.get("raw_price"):
                    price_min, price_max, currency, unit = parse_price(item.get("raw_price"))
                    item["price_min"] = price_min
                    item["price_max"] = price_max
                    item["currency"] = currency
                    item["unit"] = unit
                else:
                    item.setdefault("price_min", None)
                    item.setdefault("price_max", None)
                    item.setdefault("currency", None)
                    item.setdefault("unit", None)

                product_url = item.get("url") or item.get("source_url")
                if product_url and product_url not in product_seen:
                    products.append(item)
                    product_seen.add(product_url)

        # Extract product details from JSON-LD
        jsonld_items = extract_jsonld(soup)
        for product in jsonld_products(jsonld_items):
            item = extract_product_from_jsonld(product, url)
            item.update({
                "source": site.get("name"),
                "category": page_category,
                "scraped_at": datetime.now(timezone.utc).isoformat(),
                "source_url": url,
            })
            product_url = item.get("url") or item.get("source_url")
            if product_url and product_url not in product_seen:
                products.append(item)
                product_seen.add(product_url)

        # Discover additional links (product and pagination)
        for selector in product_link_selectors:
            for a in soup.select(selector):
                href = a.get("href")
                link = resolve_url(base_url, href)
                if not link:
                    continue
                if link in visited or link in queue:
                    continue
                if not is_same_domain(base_url, link):
                    continue
                queue.append(link)

        for selector in pagination_selectors:
            for a in soup.select(selector):
                href = a.get("href")
                link = resolve_url(base_url, href)
                if not link:
                    continue
                if link in visited or link in queue:
                    continue
                if not is_same_domain(base_url, link):
                    continue
                queue.append(link)

        if products:
            write_jsonl(args.output, products)
            products = []

        delay = crawl_delay if crawl_delay is not None else random.uniform(args.min_delay, args.max_delay)
        time.sleep(delay)


if __name__ == "__main__":
    main()
