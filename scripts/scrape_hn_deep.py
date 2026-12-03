import urllib.request
import urllib.parse
import json
import re
import html
import datetime
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
START_TS = int(datetime.datetime(2026, 10, 3, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp())
END_TS = int(datetime.datetime(2026, 12, 3, 23, 59, 59, tzinfo=datetime.timezone.utc).timestamp())
X_URL_REGEX = re.compile(r'https?://(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+')


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "FounderStoriesCollector/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8", errors="ignore"))


def clean_html(s):
    if not s:
        return ""
    s = re.sub(r"<p>", "\n", s)
    s = re.sub(r"<a[^>]+href=\"([^\"]+)\"[^>]*>.*?</a>", r" \1 ", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip()


def main():
    existing_path = OUT_DIR / "hn_raw.json"
    existing = {p["id"]: p for p in json.loads(existing_path.read_text(encoding="utf-8"))} if existing_path.exists() else {}
    x_path = OUT_DIR / "x_links_from_hn.json"
    x_links = set(json.loads(x_path.read_text(encoding="utf-8")) if x_path.exists() else [])

    # 1. Fetch ALL Ask HN stories with >= 3 comments in Oct-Dec 2026 and find every revenue/side-project thread
    ask_threads = []
    for page in range(5):
        d = fetch_json(
            f"https://hn.algolia.com/api/v1/search_by_date?tags=ask_hn"
            f"&numericFilters=created_at_i>={START_TS},created_at_i<={END_TS},num_comments>=3"
            f"&hitsPerPage=200&page={page}"
        )
        hits = d.get("hits", [])
        if not hits:
            break
        for h in hits:
            title = (h.get("title") or "").strip()
            tl = title.lower()
            if any(k in tl for k in [
                "side-project", "side project", "mrr", "arr", "revenue", "making money", "make money",
                "profitable", "bootstrapped", "indie", "solo founder", "micro-saas", "microsaas",
                "paying customers", "first customer", "passive income", "monetiz", "income", "earned", "earning",
                "sold your", "sold a", "saas", "app store"
            ]):
                if any(k in tl for k in ["revenue", "mrr", "arr", "money", "profit", "income", "earn", "paying", "customer", "bootstrapped", "sold", "monetiz", "$", "side-project", "side project", "indie"]):
                    ask_threads.append((h["objectID"], title, h.get("points") or 0, h.get("num_comments") or 0))

    print(f"[HN deep] Found {len(ask_threads)} candidate Ask HN threads", flush=True)
    for tid, ttitle, pts, nc in ask_threads:
        if not any(k in ttitle.lower() for k in ["revenue", "mrr", "money", "profit", "income", "earn", "paying", "bootstrapped", "side-project", "side project", "indie", "$", "sold"]):
            continue
        # Skip unrelated Ask HN threads
        if any(bad in ttitle.lower() for bad in ["job", "salary", "interview", "layoff", "hiring", "freelancer"]):
            continue
        print(f"  Mining Ask HN {tid} ({pts}pts/{nc}c): {ttitle[:80]}", flush=True)
        try:
            thread = fetch_json(f"https://hn.algolia.com/api/v1/items/{tid}")
        except Exception:
            continue
        for child in thread.get("children", []):
            cid = child.get("id")
            ctext = clean_html(child.get("text") or "")
            created = child.get("created_at_i") or 0
            if not ctext or len(ctext) < 90 or created < START_TS or created > END_TS:
                continue
            for xl in X_URL_REGEX.findall(ctext):
                x_links.add(xl)
            # Must mention concrete revenue/profit numbers AND building/running a product
            if re.search(r'(\$\s?\d|€\s?\d|£\s?\d|\d+k\s*/?\s*mo|\d+k\s*mrr|\d+k\s*arr)', ctext, re.I) and \
               re.search(r'\b(built|made|run|running|launched|app|saas|tool|site|extension|product|project|platform|bot|api|customers|users|subscribers|revenue|mrr|profit)\b', ctext, re.I):
                dt_str = (child.get("created_at") or "")[:10]
                existing[f"hn_comment_{cid}"] = {
                    "id": f"hn_comment_{cid}",
                    "platform": "Hacker News",
                    "subplatform": "Ask HN Builder Reply",
                    "title": f"{ttitle} — by {child.get('author')}",
                    "author": child.get("author") or "unknown",
                    "date": dt_str,
                    "timestamp": created,
                    "url": f"https://news.ycombinator.com/item?id={cid}",
                    "external_url": "",
                    "score": child.get("points") or 0,
                    "comments": len(child.get("children") or []),
                    "body": ctext[:4000],
                    "parent_thread": ttitle,
                }

    # 2. Fetch ALL stories with points>=5 in Oct-Dec 2026 whose title mentions $/k MRR, revenue, bootstrapped, solo, SaaS, profit
    for q in [
        "bootstrapped", "MRR", "ARR", "solo founder", "micro-SaaS", "paying customers",
        "profitable side", "per month", "/month", "in revenue", "first customer", "indie hacker",
        "sold my", "acquired", "built a", "I built"
    ]:
        try:
            d = fetch_json(
                f"https://hn.algolia.com/api/v1/search?query={urllib.parse.quote(q)}"
                f"&tags=story&restrictSearchableAttributes=title"
                f"&numericFilters=created_at_i>={START_TS},created_at_i<={END_TS},points>=3&hitsPerPage=100"
            )
        except Exception:
            continue
        for h in d.get("hits", []):
            oid = h.get("objectID")
            title = (h.get("title") or "").strip()
            stext = clean_html(h.get("story_text") or "")
            surl = h.get("url") or ""
            created = h.get("created_at_i") or 0
            for xl in X_URL_REGEX.findall(f"{surl} {stext}"):
                x_links.add(xl)
            if re.search(r'(\$\s?\d|€\s?\d|£\s?\d|\bmrr\b|\barr\b|\bbootstrapped\b|\bprofitable\b|\bpaying customer|\brevenue\b|\bprofit\b|\bsold my\b)', f"{title}\n{stext}", re.I):
                dt_str = (h.get("created_at") or "")[:10]
                existing[f"hn_{oid}"] = {
                    "id": f"hn_{oid}",
                    "platform": "Hacker News",
                    "subplatform": "Show HN" if title.lower().startswith("show hn") else ("Ask HN" if title.lower().startswith("ask hn") else "Hacker News"),
                    "title": title,
                    "author": h.get("author") or "unknown",
                    "date": dt_str,
                    "timestamp": created,
                    "url": f"https://news.ycombinator.com/item?id={oid}",
                    "external_url": surl,
                    "score": h.get("points") or 0,
                    "comments": h.get("num_comments") or 0,
                    "body": stext[:4000],
                }

    # 3. Also search HN comments directly for solo founders sharing concrete MRR numbers
    for q in ['"MRR" "I built"', '"MRR" "side project"', '"/mo" "I built"', '"paying customers" "I built"', '"profitable" "I built"']:
        try:
            d = fetch_json(
                f"https://hn.algolia.com/api/v1/search?query={urllib.parse.quote(q)}"
                f"&tags=comment&numericFilters=created_at_i>={START_TS},created_at_i<={END_TS}&hitsPerPage=60"
            )
            for h in d.get("hits", []):
                cid = h.get("objectID")
                ctext = clean_html(h.get("comment_text") or "")
                created = h.get("created_at_i") or 0
                if len(ctext) < 100:
                    continue
                for xl in X_URL_REGEX.findall(ctext):
                    x_links.add(xl)
                if re.search(r'(\$\s?\d|€\s?\d|£\s?\d)', ctext) and re.search(r'\b(mrr|arr|revenue|profit|/mo|/month|per month|a month|paying customers)\b', ctext, re.I):
                    dt_str = (h.get("created_at") or "")[:10]
                    stitle = h.get("story_title") or "HN Discussion"
                    existing[f"hn_comment_{cid}"] = {
                        "id": f"hn_comment_{cid}",
                        "platform": "Hacker News",
                        "subplatform": "HN Founder Comment",
                        "title": f"{stitle} — Founder story by {h.get('author')}",
                        "author": h.get("author") or "unknown",
                        "date": dt_str,
                        "timestamp": created,
                        "url": f"https://news.ycombinator.com/item?id={cid}",
                        "external_url": "",
                        "score": h.get("points") or 0,
                        "comments": 0,
                        "body": ctext[:4000],
                        "parent_thread": stitle,
                    }
        except Exception:
            pass

    final = sorted(existing.values(), key=lambda x: (x.get("score", 0), x.get("comments", 0)), reverse=True)
    existing_path.write_text(json.dumps(final, indent=2, ensure_ascii=False), encoding="utf-8")
    x_path.write_text(json.dumps(sorted(x_links), indent=2), encoding="utf-8")
    print(f"\n[HN DEEP DONE] Total HN items: {len(final)}, Total X links: {len(x_links)}", flush=True)


if __name__ == "__main__":
    main()
