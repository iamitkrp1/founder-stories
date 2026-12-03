import urllib.request
import urllib.parse
import json
import re
import html
import datetime
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

START_DT = datetime.datetime(2026, 10, 3, 0, 0, 0, tzinfo=datetime.timezone.utc)
END_DT = datetime.datetime(2026, 12, 3, 23, 59, 59, tzinfo=datetime.timezone.utc)
START_TS = int(START_DT.timestamp())
END_TS = int(END_DT.timestamp())

X_URL_REGEX = re.compile(r'https?://(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+')
REV_REGEX = re.compile(
    r'(\$\s?\d[\d,]*(?:\.\d+)?\s*(?:k|m|K|M)?\s*(?:/\s*(?:mo|month|yr|year)|mrr|arr|revenue|profit|sales|monthly|per month|a month)|'
    r'\b\d[\d,]*(?:\.\d+)?\s*(?:k|K)\s*(?:mrr|arr)\b|'
    r'€\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?\s*(?:/mo|mrr|arr|revenue|profit)|'
    r'\b(?:mrr|arr|profitable|bootstrapped|paying customers|paying users|sold my|acquired)\b)',
    re.IGNORECASE,
)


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
    items = {}
    x_links = set()

    # 1. Search HN stories with targeted founder/revenue queries
    story_queries = [
        ("story", "MRR"),
        ("story", "ARR"),
        ("story", "revenue"),
        ("story", "profitable"),
        ("story", "bootstrapped"),
        ("story", "micro-saas"),
        ("story", "indie hacker"),
        ("story", "side project"),
        ("story", "paying customers"),
        ("show_hn", "revenue"),
        ("show_hn", "MRR"),
        ("show_hn", "profitable"),
        ("show_hn", "customers"),
        ("show_hn", "bootstrapped"),
        ("show_hn", "AI"),
        ("ask_hn", "side-projects"),
        ("ask_hn", "revenue"),
        ("ask_hn", "MRR"),
        ("ask_hn", "making money"),
        ("ask_hn", "profitable"),
    ]

    ask_thread_ids = set()

    for tag, q in story_queries:
        url = (
            f"https://hn.algolia.com/api/v1/search?query={urllib.parse.quote(q)}"
            f"&tags={tag}&numericFilters=created_at_i>={START_TS},created_at_i<={END_TS}&hitsPerPage=100"
        )
        try:
            d = fetch_json(url)
        except Exception as e:
            print(f"[HN] err {tag}/{q}: {e}", flush=True)
            continue

        for h in d.get("hits", []):
            oid = h.get("objectID")
            title = (h.get("title") or "").strip()
            stext = clean_html(h.get("story_text") or "")
            surl = h.get("url") or ""
            created = h.get("created_at_i") or 0
            if created < START_TS or created > END_TS:
                continue

            for xl in X_URL_REGEX.findall(f"{surl} {stext}"):
                x_links.add(xl)

            # Track Ask HN threads where makers share their own revenue/side projects
            if tag == "ask_hn" and any(k in title.lower() for k in ("side-project", "side project", "revenue", "mrr", "making", "profitable", "bootstrapped", "solopreneur", "indie")):
                if (h.get("num_comments") or 0) >= 5:
                    ask_thread_ids.add((oid, title))

            combined = f"{title}\n{stext}"
            if not REV_REGEX.search(combined):
                continue

            dt_str = (h.get("created_at") or "")[:10]
            items[f"hn_{oid}"] = {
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

    print(f"[HN] Story candidates: {len(items)}, Ask HN revenue threads to mine: {len(ask_thread_ids)}", flush=True)

    # 2. Mine real maker comments from Ask HN side-project / revenue threads (each comment has its own HN permalink!)
    for tid, ttitle in sorted(ask_thread_ids):
        print(f"  [HN Thread] {tid}: {ttitle[:80]}", flush=True)
        try:
            thread = fetch_json(f"https://hn.algolia.com/api/v1/items/{tid}")
        except Exception as e:
            print(f"    err: {e}", flush=True)
            continue

        for child in thread.get("children", []):
            cid = child.get("id")
            ctext = clean_html(child.get("text") or "")
            created = child.get("created_at_i") or 0
            if not ctext or len(ctext) < 80:
                continue
            if created < START_TS or created > END_TS:
                continue
            for xl in X_URL_REGEX.findall(ctext):
                x_links.add(xl)
            # Must mention actual money/MRR/revenue/profit
            if not re.search(r'(\$\s?\d|€\s?\d|£\s?\d|\bmrr\b|\barr\b|\bprofit)', ctext, re.I):
                continue
            dt_str = (child.get("created_at") or "")[:10]
            first_line = ctext.split("\n")[0][:120]
            items[f"hn_comment_{cid}"] = {
                "id": f"hn_comment_{cid}",
                "platform": "Hacker News",
                "subplatform": "Ask HN Builder Reply",
                "title": f"{ttitle} — Reply by {child.get('author')}",
                "author": child.get("author") or "unknown",
                "date": dt_str,
                "timestamp": created,
                "url": f"https://news.ycombinator.com/item?id={cid}",
                "external_url": "",
                "score": child.get("points") or 0,
                "comments": len(child.get("children") or []),
                "body": ctext[:4000],
                "parent_thread": ttitle,
                "snippet": first_line,
            }

    # 3. Also search HN comments directly for solo founders sharing X links with MRR/revenue
    for q in ["x.com MRR", "x.com revenue", "x.com SaaS", "twitter.com MRR", "MRR built", "Show HN MRR"]:
        try:
            d = fetch_json(
                f"https://hn.algolia.com/api/v1/search?query={urllib.parse.quote(q)}"
                f"&tags=comment&numericFilters=created_at_i>={START_TS},created_at_i<={END_TS}&hitsPerPage=100"
            )
            for h in d.get("hits", []):
                txt = clean_html(h.get("comment_text") or "")
                for xl in X_URL_REGEX.findall(txt):
                    x_links.add(xl)
        except Exception:
            pass

    final = sorted(items.values(), key=lambda x: (x.get("score", 0), x.get("comments", 0)), reverse=True)
    (OUT_DIR / "hn_raw.json").write_text(json.dumps(final, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "x_links_from_hn.json").write_text(json.dumps(sorted(x_links), indent=2), encoding="utf-8")
    print(f"\n[HN DONE] Saved {len(final)} items and {len(x_links)} X links.", flush=True)


if __name__ == "__main__":
    main()
