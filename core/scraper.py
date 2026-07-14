from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
import feedparser
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

@dataclass
class ScrapedArticle:
    title: str
    url: str
    published_at: str
    content: str
    source: str

class Scraper:
    def __init__(self, timeout_seconds: int = 30) -> None:
        self.timeout_seconds = timeout_seconds
        self.user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    async def collect_articles(self, site_name: str, site_type: str, url: str) -> list[ScrapedArticle]:
        if site_type == "rss":
            return self._parse_rss(site_name, url)
        return await self._parse_html(site_name, url)

    def _parse_rss(self, site_name: str, url: str) -> list[ScrapedArticle]:
        feed = feedparser.parse(url)
        return [ScrapedArticle(entry.title, entry.link, entry.get("published", ""), entry.get("summary", ""), site_name) for entry in feed.entries[:5]]

    async def _parse_html(self, site_name: str, url: str) -> list[ScrapedArticle]:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(user_agent=self.user_agent)
            await page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_seconds * 1000)
            html = await page.content()
            await browser.close()
            
            soup = BeautifulSoup(html, "html.parser")
            articles = []
            for item in soup.select("div.post-block")[:5]:
                title_el = item.select_one("h2.post-block__title a")
                if title_el:
                    articles.append(ScrapedArticle(title_el.text.strip(), title_el['href'], datetime.today().date().isoformat(), "Content placeholder", site_name))
            return articles

async def scrape_site(site_name: str, site_type: str, url: str, timeout_seconds: int = 30) -> list[ScrapedArticle]:
    scraper = Scraper(timeout_seconds=timeout_seconds)
    return await scraper.collect_articles(site_name, site_type, url)