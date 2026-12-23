"""Gundem/trend toplayici: birden cok kaynaktan guncel basliklar."""
import time
import urllib.parse

import feedparser
import requests

GNEWS = "https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"

SOURCES = [
    ("Google News", GNEWS.format(q=urllib.parse.quote("network security OR cybersecurity when:1d"), hl="en-US", gl="US", ceid="US:en")),
    ("Google News TR", GNEWS.format(q=urllib.parse.quote("ag guvenligi OR siber guvenlik OR Cisco OR Huawei when:1d"), hl="tr", gl="TR", ceid="TR:tr")),
    ("Google News", GNEWS.format(q=urllib.parse.quote("Cisco OR Huawei OR Aruba networks OR switching when:2d"), hl="en-US", gl="US", ceid="US:en")),
    ("r/networking", "https://www.reddit.com/r/networking/hot/.rss?limit=10"),
]
HN = "https://hn.algolia.com/api/v1/search_by_date?query={q}&tags=story&hitsPerPage=5"


def _feed(url, source, out, seen, limit):
    try:
        for e in feedparser.parse(url).entries[:limit]:
            title = " ".join(str(e.get("title") or "").split())
            if len(title) < 15 or title.lower() in seen:
                continue
            seen.add(title.lower())
            ts = 0.0
            try:
                ts = time.mktime(e.published_parsed)
            except Exception:
                pass
            out.append({"title": title, "source": source, "ts": ts})
    except Exception as exc:
        print(f"Trend kaynagi atlandi ({source}): {str(exc)[:120]}")


def _hn(out, seen, limit):
    try:
        for q in ("cisco", "network security", "huawei"):
            r = requests.get(HN.format(q=urllib.parse.quote(q)), timeout=15)
            for h in (r.json().get("hits") or [])[:limit]:
                title = " ".join(str(h.get("title") or "").split())
                if len(title) < 15 or title.lower() in seen:
                    continue
                seen.add(title.lower())
                out.append({"title": title, "source": "Hacker News",
                            "ts": float(h.get("created_i") or 0)})
    except Exception as exc:
        print("HN trend atlandi:", str(exc)[:100])


def gather(limit=12):
    """Son 1-2 gunun en guncel basliklarini dondurur (yeniden eskiye)."""
    out, seen = [], set()
    for source, url in SOURCES:
        _feed(url, source, out, seen, 6)
    _hn(out, seen, 4)
    out.sort(key=lambda x: x["ts"], reverse=True)
    return out[:limit]


def headlines(n=10):
    return [t["title"] for t in gather(n)]


def trends_text(n=10):
    items = gather(n)
    if not items:
        return "(su an gundem verisi alinamadi)"
    return "\n".join(f"- {t['title']}" for t in items)
