import urllib.request
import urllib.parse
import json
import re
import time
import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

START_DT = datetime.datetime(2026, 10, 3, 0, 0, 0, tzinfo=datetime.timezone.utc)
END_DT = datetime.datetime(2026, 12, 3, 23, 59, 59, tzinfo=datetime.timezone.utc)
START_TS = int(START_DT.timestamp())
END_TS = int(END_DT.timestamp())

# Target subreddits where solo builders / indie hackers post genuine profit stories
# (sub_name, max_pages) - each page = 100 posts
SUBREDDITS = [
    ("microsaas", 40),
    ("indiehackers", 40),
    ("SaaS", 55),
    ("SideProject", 55),
    ("Entrepreneur", 15),
    ("AppBusiness", 30),
    ("SoloDevelopment", 30),
    ("vibecoding", 35),
    ("startups", 20),
    ("chrome_extensions", 15),
    ("iOSProgramming", 20),
    ("AI_Agents", 20),
]

REV_REGEX = re.compile(
    r'(\$\s?\d[\d,]*(?:\.\d+)?\s*(?:k|m|K|M)?\s*(?:/\s*(?:mo|month|yr|year|wk|week|day)|mrr|arr|revenue|profit|sales|net|gross|monthly|per month|a month|in revenue|in sales|in profit|earned|made|making|sold)|'
    r'(?:hit|reached|crossed|passed|making|made|earning|earned|generating|generated|at|to|from \$0 to)\s+\$?\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?\s*(?:mrr|arr|/mo|/month|per month|a month|revenue|profit|sales)|'
    r'\b\d[\d,]*(?:\.\d+)?\s*(?:k|K)\s*(?:mrr|arr)\b|'
    r'€\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?\s*(?:/mo|mrr|arr|revenue|profit|monthly)?|'
    r'£\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?\s*(?:/mo|mrr|arr|revenue|profit|monthly)?|'
    r'\bprofitable\b.{0,40}\$\d|\$\d.{0,40}\bprofitable\b|'
    r'\bfirst\s+\$\d|\bsold\s+(?:my|our)\s+(?:saas|app|tool|extension|site|startup|project)\s+for\s+\$)',
    re.IGNORECASE,
)

BUILD_REGEX = re.compile(
    r'\b(built|made|launched|created|coded|shipped|developed|solo|indie|side project|saas|micro-?saas|app|extension|tool|platform|website|wrapper|ai|bot|plugin|script|product|startup|mrr|arr|paying customers|paying users|subscribers|stripe|revenue|profit)\b',
    re.IGNORECASE,
)

X_URL_REGEX = re.compile(r'https?://(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+')


def fetch_json(url, retries=3):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "FounderStoriesCollector/1.0 (+local research)"},
            )
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8", errors="ignore"))
        except Exception as e:
            if attempt == retries - 1:
                print(f"  [ERR] {url[:90]} -> {e}", flush=True)
                return None
            time.sleep(1.5 * (attempt + 1))
    return None


def scrape_subreddit(sub, max_pages):
    candidates = []
    x_links = set()
    before_ts = END_TS
    scanned = 0
    pages = 0
    oldest_seen = None

    while pages < max_pages and before_ts > START_TS:
        url = (
            f"https://arctic-shift.photon-reddit.com/api/posts/search"
            f"?subreddit={urllib.parse.quote(sub)}&after={START_TS}&before={before_ts}&limit=100&sort=desc"
        )
        data = fetch_json(url)
        if not data or not data.get("data"):
            break
        posts = data["data"]
        pages += 1
        scanned += len(posts)

        for p in posts:
            created = p.get("created_utc") or 0
            if created < START_TS or created > END_TS:
                continue
            title = (p.get("title") or "").strip()
            body = (p.get("selftext") or "").strip()
            if body in ("[removed]", "[deleted]"):
                body = ""
            ext_url = p.get("url") or ""
            full_text = f"{title}\n{body}\n{ext_url}"

            for xl in X_URL_REGEX.findall(full_text):
                x_links.add(xl)

            # Skip low-effort or removed/empty spam with zero engagement unless clear title+body
            score = p.get("score") or 0
            num_comments = p.get("num_comments") or 0
            if not title or len(body) < 80 and score < 5:
                continue

            # Must have revenue/profit signal AND build/tech signal
            rev_m = REV_REGEX.search(title) or REV_REGEX.search(body[:2500])
            if not rev_m:
                continue
            if not BUILD_REGEX.search(full_text[:2500]):
                continue

            dt_str = datetime.datetime.fromtimestamp(created, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
            permalink = p.get("permalink") or f"/r/{sub}/comments/{p.get('id')}/"
            candidates.append({
                "id": f"reddit_{p.get('id')}",
                "platform": "Reddit",
                "subplatform": f"r/{sub}",
                "title": title,
                "author": p.get("author") or "unknown",
                "date": dt_str,
                "timestamp": created,
                "url": f"https://www.reddit.com{permalink}",
                "external_url": ext_url if "reddit.com" not in ext_url else "",
                "score": score,
                "comments": num_comments,
                "revenue_match": rev_m.group(0).strip(),
                "body": body[:4000],
            })

        last_ts = posts[-1].get("created_utc") or 0
        oldest_seen = datetime.datetime.fromtimestamp(last_ts, tz=datetime.timezone.utc).strftime("%Y-%m-%d")
        if last_ts >= before_ts or len(posts) < 95:
            break
        before_ts = last_ts - 1
        time.sleep(0.25)

    print(
        f"[Reddit] r/{sub}: scanned={scanned} ({pages} pages, oldest={oldest_seen}) -> candidates={len(candidates)}, x_links={len(x_links)}",
        flush=True,
    )
    return candidates, x_links


def main():
    all_candidates = []
    all_x_links = set()

    # Keep concurrency polite (3 workers) so Arctic Shift never rate-limits us
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(scrape_subreddit, sub, mp): sub for sub, mp in SUBREDDITS}
        for fut in as_completed(futs):
            cands, xls = fut.result()
            all_candidates.extend(cands)
            all_x_links.update(xls)

    # Deduplicate by id
    dedup = {}
    for c in all_candidates:
        dedup[c["id"]] = c
    final = sorted(dedup.values(), key=lambda x: (x["score"], x["comments"], x["timestamp"]), reverse=True)

    (OUT_DIR / "reddit_raw.json").write_text(json.dumps(final, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "x_links_from_reddit.json").write_text(json.dumps(sorted(all_x_links), indent=2), encoding="utf-8")
    print(f"\n[Reddit DONE] Saved {len(final)} candidates and {len(all_x_links)} X links.", flush=True)


if __name__ == "__main__":
    main()
