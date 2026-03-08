"""
scraper.py
==========
A flexible web scraper for extracting structured data from websites.

Features:
    - Scrape headlines, links, images, or custom CSS selectors from any page
    - Crawl multiple URLs from a list or sitemap
    - Export results to JSON or CSV
    - Polite scraping: configurable delays and user-agent headers
    - Error handling with automatic retries

Dependencies:
    pip install requests beautifulsoup4

Author: Daxton Dow
GitHub: https://github.com/DaxtonDow9256
"""

import csv
import json
import time
import random
import argparse
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    raise ImportError(
        "Missing dependencies. Run: pip install requests beautifulsoup4"
    )


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}
DEFAULT_DELAY = (1.0, 3.0)   # random delay range in seconds (polite scraping)
MAX_RETRIES   = 3


# ---------------------------------------------------------------------------
# Core fetch
# ---------------------------------------------------------------------------
def fetch_page(url: str, retries: int = MAX_RETRIES, timeout: int = 10) -> BeautifulSoup | None:
    """
    Fetch a web page and return a BeautifulSoup parse tree.

    Retries automatically on transient network errors.

    Args:
        url:     The URL to fetch.
        retries: Number of retry attempts on failure.
        timeout: Request timeout in seconds.

    Returns:
        A BeautifulSoup object, or None if all attempts fail.
    """
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
            response.raise_for_status()
            return BeautifulSoup(response.text, "html.parser")
        except requests.RequestException as e:
            print(f"[Attempt {attempt}/{retries}] Error fetching {url}: {e}")
            if attempt < retries:
                time.sleep(2 ** attempt)   # exponential backoff

    return None


def _polite_delay(delay_range: tuple = DEFAULT_DELAY) -> None:
    """Sleep for a random duration to avoid overwhelming servers."""
    time.sleep(random.uniform(*delay_range))


# ---------------------------------------------------------------------------
# Extractors
# ---------------------------------------------------------------------------
def scrape_headlines(soup: BeautifulSoup, tags: list = None) -> list[dict]:
    """
    Extract all headline elements from a page.

    Args:
        soup: Parsed BeautifulSoup object.
        tags: List of HTML tags to treat as headlines (default: h1–h4).

    Returns:
        List of dicts with 'tag' and 'text' keys.
    """
    if tags is None:
        tags = ["h1", "h2", "h3", "h4"]

    results = []
    for tag in tags:
        for element in soup.find_all(tag):
            text = element.get_text(strip=True)
            if text:
                results.append({"tag": tag, "text": text})
    return results


def scrape_links(soup: BeautifulSoup, base_url: str = "") -> list[dict]:
    """
    Extract all hyperlinks from a page.

    Args:
        soup:     Parsed BeautifulSoup object.
        base_url: Base URL for resolving relative links.

    Returns:
        List of dicts with 'text' and 'href' keys.
    """
    results = []
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if base_url:
            href = urljoin(base_url, href)
        text = a.get_text(strip=True)
        results.append({"text": text or "[no text]", "href": href})
    return results


def scrape_images(soup: BeautifulSoup, base_url: str = "") -> list[dict]:
    """
    Extract all images from a page.

    Args:
        soup:     Parsed BeautifulSoup object.
        base_url: Base URL for resolving relative src paths.

    Returns:
        List of dicts with 'alt' and 'src' keys.
    """
    results = []
    for img in soup.find_all("img", src=True):
        src = img["src"]
        if base_url:
            src = urljoin(base_url, src)
        results.append({"alt": img.get("alt", ""), "src": src})
    return results


def scrape_selector(soup: BeautifulSoup, selector: str) -> list[str]:
    """
    Extract text from all elements matching a CSS selector.

    Args:
        soup:     Parsed BeautifulSoup object.
        selector: A CSS selector string, e.g. 'div.article > p'.

    Returns:
        List of text strings from matched elements.
    """
    return [el.get_text(strip=True) for el in soup.select(selector) if el.get_text(strip=True)]


# ---------------------------------------------------------------------------
# Multi-URL crawl
# ---------------------------------------------------------------------------
def crawl(
    urls: list[str],
    mode: str = "headlines",
    selector: str = None,
    delay_range: tuple = DEFAULT_DELAY,
) -> list[dict]:
    """
    Crawl a list of URLs and scrape each one.

    Args:
        urls:        List of URLs to visit.
        mode:        One of 'headlines', 'links', 'images', 'selector'.
        selector:    CSS selector (required when mode='selector').
        delay_range: (min, max) seconds to wait between requests.

    Returns:
        List of result dicts, each with a 'url' field plus extracted data.
    """
    all_results = []

    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] Scraping: {url}")
        soup = fetch_page(url)

        if soup is None:
            all_results.append({"url": url, "error": "Failed to fetch"})
            continue

        if mode == "headlines":
            data = scrape_headlines(soup)
        elif mode == "links":
            data = scrape_links(soup, base_url=url)
        elif mode == "images":
            data = scrape_images(soup, base_url=url)
        elif mode == "selector":
            if not selector:
                raise ValueError("A CSS selector must be provided in 'selector' mode.")
            data = scrape_selector(soup, selector)
        else:
            raise ValueError(f"Unknown mode: '{mode}'")

        all_results.append({"url": url, "data": data, "count": len(data)})

        if i < len(urls):
            _polite_delay(delay_range)

    return all_results


# ---------------------------------------------------------------------------
# Export helpers
# ---------------------------------------------------------------------------
def export_json(results: list, output_path: str) -> None:
    """
    Save results to a JSON file.

    Args:
        results:     List of scraped result dicts.
        output_path: Destination file path.
    """
    path = Path(output_path)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(
            {"scraped_at": datetime.now().isoformat(), "results": results},
            f, indent=2, ensure_ascii=False
        )
    print(f"Saved JSON → {path}")


def export_csv(results: list, output_path: str) -> None:
    """
    Save flat results to a CSV file.

    Best used with 'headlines' or 'selector' modes.

    Args:
        results:     List of scraped result dicts.
        output_path: Destination file path.
    """
    path = Path(output_path)
    rows = []
    for entry in results:
        url = entry.get("url", "")
        for item in entry.get("data", []):
            if isinstance(item, dict):
                rows.append({"url": url, **item})
            else:
                rows.append({"url": url, "value": item})

    if not rows:
        print("No data to write.")
        return

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved CSV → {path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Web Scraper — extract data from websites.")
    parser.add_argument("urls", nargs="+", help="One or more URLs to scrape")
    parser.add_argument("--mode", choices=["headlines", "links", "images", "selector"],
                        default="headlines", help="What to extract (default: headlines)")
    parser.add_argument("--selector", help="CSS selector (required for --mode selector)")
    parser.add_argument("--output", default="results", help="Output filename without extension")
    parser.add_argument("--format", choices=["json", "csv", "both"], default="json",
                        help="Output format (default: json)")

    args = parser.parse_args()

    results = crawl(args.urls, mode=args.mode, selector=args.selector)

    if args.format in ("json", "both"):
        export_json(results, f"{args.output}.json")
    if args.format in ("csv", "both"):
        export_csv(results, f"{args.output}.csv")
