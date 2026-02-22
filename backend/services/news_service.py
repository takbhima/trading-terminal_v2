"""
MultiSourceNewsService — concrete INewsSource.
Implements a fallback chain: yfinance → Yahoo RSS → Moneycontrol → ET → Reuters.
Single Responsibility: fetch and classify news articles.
Liskov Substitution: any code depending on INewsSource works with this class unchanged.
"""
import time
import xml.etree.ElementTree as ET
import urllib.request as _ur
from typing import List

from backend.interfaces import INewsSource
from backend.interfaces.news_source import NewsArticle

# ── Category classifier ──────────────────────────────────────────────────────
_CATS = [
    (["result","profit","revenue","earnings","quarterly","q1","q2","q3","q4","fy","net income"], "Earnings",   "📊"),
    (["dividend","bonus","buyback","split","rights issue"],                                       "Corporate",  "💰"),
    (["merger","acquisition","takeover","deal","stake","buy out"],                                "M&A",        "🤝"),
    (["rbi","fed","sebi","rate","repo","inflation","gdp","policy","monetary"],                    "Policy",     "🏦"),
    (["war","crisis","sanction","geopolit","conflict","ukraine","russia","china","iran"],          "Geopolitical","⚠️"),
    (["crash","circuit","halt","suspension","fraud","scam","default","bankruptcy"],               "Risk",       "🚨"),
    (["ipo","listing","nfo","fundraise","public offer"],                                           "IPO",        "🚀"),
    (["upgrade","downgrade","target","outperform","buy rating","sell rating","initiate"],          "Analyst",    "🎯"),
    (["nasdaq","dow jones","s&p","ftse","nikkei","world market","global market"],                 "Global Mkt", "🌍"),
    (["oil","gold","crude","commodity","silver","currency","bitcoin","crypto"],                    "Commodity",  "🛢️"),
]
_POS = ["rise","rally","gain","surge","strong","beat","high","growth","bullish","outperform",
        "soar","jump","climb","boost","profit","positive","recovery","rebound"]
_NEG = ["fall","drop","loss","crash","decline","downgrade","weak","miss","cut","risk",
        "crisis","bearish","plunge","slump","concern","halt","fraud","disappoints","fear"]


def _categorise(title: str):
    t = title.lower()
    for kws, cat, icon in _CATS:
        if any(k in t for k in kws):
            return cat, icon
    return "Market", "📰"


def _sentiment(title: str):
    t = title.lower()
    p = sum(1 for w in _POS if w in t)
    n = sum(1 for w in _NEG if w in t)
    if p > n:  return "positive", min(92, 55 + p * 10)
    if n > p:  return "negative", max(8,  45 - n * 10)
    return "neutral", 50


def _age(ts: float) -> str:
    s = time.time() - ts
    if s < 60:    return "just now"
    if s < 3600:  return f"{int(s/60)}m ago"
    if s < 86400: return f"{int(s/3600)}h ago"
    return f"{int(s/86400)}d ago"


def _make_article(title: str, source: str, url: str, ts: float, sym: str) -> NewsArticle:
    cat, icon = _categorise(title)
    sent, score = _sentiment(title)
    return NewsArticle(
        title=title, source=source, url=url,
        age=_age(ts), timestamp=ts,
        category=cat, icon=icon,
        sentiment=sent, score=score, symbol=sym,
    )


class MultiSourceNewsService(INewsSource):
    """Fetches news from multiple sources with graceful degradation."""

    def fetch(self, symbols: List[str], max_per_symbol: int = 5) -> List[NewsArticle]:
        articles: List[NewsArticle] = []
        seen: set = set()

        def add(items):
            for a in items:
                key = a.title[:55].lower().strip()
                if key and key not in seen:
                    seen.add(key)
                    articles.append(a)

        for sym in symbols[:8]:
            items = self._yf_news(sym, max_per_symbol) or self._rss_yahoo(sym, max_per_symbol)
            add(items)

        for feed_fn in [self._rss_mc, self._rss_et, self._rss_reuters]:
            if len(articles) >= 15:
                break
            add(feed_fn(5))

        articles.sort(key=lambda a: a.timestamp, reverse=True)
        return articles[:25]

    # ── Sources ──────────────────────────────────────────────────────────────

    @staticmethod
    def _yf_news(sym: str, count: int) -> List[NewsArticle]:
        try:
            import yfinance as yf
            ticker = yf.Ticker(sym)
            try:
                raw = ticker.get_news(count=count)
            except TypeError:
                raw = ticker.get_news()
            if not raw:
                return []
            out = []
            for item in raw[:count]:
                title  = item.get("title") or item.get("content", {}).get("title", "")
                if not title:
                    continue
                source = item.get("publisher") or item.get("content", {}).get("provider", {}).get("displayName", "Yahoo Finance")
                url    = item.get("link") or item.get("content", {}).get("canonicalUrl", {}).get("url", "#")
                ts     = item.get("providerPublishTime") or item.get("content", {}).get("pubDate") or time.time()
                if isinstance(ts, str):
                    try:
                        from datetime import datetime
                        ts = datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
                    except Exception:
                        ts = time.time()
                out.append(_make_article(title, source, url, float(ts), sym))
            return out
        except Exception as e:
            print(f"[NEWS] yf {sym}: {e}")
            return []

    @staticmethod
    def _rss_yahoo(sym: str, count: int) -> List[NewsArticle]:
        sym_enc = sym.replace("^", "%5E").replace("&", "%26")
        url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={sym_enc}&region=US&lang=en-US"
        return MultiSourceNewsService._parse_rss(url, sym, count, "Yahoo Finance RSS")

    @staticmethod
    def _rss_mc(count: int) -> List[NewsArticle]:
        return MultiSourceNewsService._parse_rss(
            "https://www.moneycontrol.com/rss/latestnews.xml", "MC_GENERAL", count, "Moneycontrol")

    @staticmethod
    def _rss_et(count: int) -> List[NewsArticle]:
        return MultiSourceNewsService._parse_rss(
            "https://economictimes.indiatimes.com/markets/rss.cms", "MARKET_GENERAL", count, "Economic Times")

    @staticmethod
    def _rss_reuters(count: int) -> List[NewsArticle]:
        return MultiSourceNewsService._parse_rss(
            "https://feeds.reuters.com/reuters/businessNews", "GLOBAL_GENERAL", count, "Reuters")

    @staticmethod
    def _parse_rss(url: str, sym: str, count: int, source_name: str) -> List[NewsArticle]:
        try:
            req = _ur.Request(url, headers={
                "User-Agent": "Mozilla/5.0",
                "Accept":     "application/rss+xml, application/xml, text/xml",
            })
            with _ur.urlopen(req, timeout=6) as resp:
                xml_data = resp.read().decode("utf-8", errors="ignore")
            root  = ET.fromstring(xml_data)
            items = root.findall(".//item")
            out   = []
            for item in items[:count]:
                title = (item.findtext("title") or "").strip()
                if not title:
                    continue
                link = (item.findtext("link") or "#").strip()
                pub  = item.findtext("pubDate") or ""
                try:
                    from email.utils import parsedate_to_datetime
                    ts = parsedate_to_datetime(pub).timestamp()
                except Exception:
                    ts = time.time() - 3600
                src = item.findtext("source") or source_name
                out.append(_make_article(title, src, link, ts, sym))
            return out
        except Exception as e:
            print(f"[NEWS] RSS {url[:40]}: {e}")
            return []
