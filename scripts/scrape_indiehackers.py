import urllib.request
import gzip
import json
import re
import html
import time
import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = "2026-10-03"
END_DATE = "2026-12-03"

SLUG_REV_REGEX = re.compile(
    r'(mrr|arr|revenue|profit|profitable|paying-customer|paying-user|first-dollar|first-sale|first-customer|'
    r'made-\d|hit-\d|reached-\d|crossed-\d|grew-to-\d|scaled-to-\d|from-0-to-\d|0-to-\d|\d+k-mo|\d+k-month|'
    r'\d+k-in-|\d+k-mrr|\d+k-arr|\d+-mrr|\d+-month|\d+-per-month|sold-my|sold-our|acquired|acquisition|exit|'
    r'bootstrapped|making-\d|earning-\d|generated-\d|stripe|month-\d|subscribers|customers-in)',
    re.IGNORECASE,
)

BODY_REV_REGEX = re.compile(
    r'(\$\s?\d[\d,]*(?:\.\d+)?\s*(?:k|m|K|M)?\s*(?:/\s*(?:mo|month|yr|year)|mrr|arr|revenue|profit|sales|monthly|per month|a month|in revenue|in sales|earned|made|sold)?|'
    r'€\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?\s*(?:/mo|mrr|arr|revenue|profit)?|'
    r'£\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?\s*(?:/mo|mrr|arr|revenue|profit)?|'
    r'\b\d[\d,]*(?:\.\d+)?\s*(?:k|K)\s*(?:mrr|arr)\b)',
    re.IGNORECASE,
)

X_URL_REGEX = re.compile(r'https?://(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+')


def fetch(url, retries=2):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                    "Accept-Encoding": "gzip",
                },
            )
            with urllib.request.urlopen(req, timeout=15) as r:
                data = r.read()
                if data[:2] == b"\x1f\x8b":
                    data = gzip.decompress(data)
                return data.decode("utf-8", errors="ignore")
        except Exception:
            if attempt == retries - 1:
                return ""
            time.sleep(1.0)
    return ""


def collect_sitemap_urls():
    urls = []
    for i in [1, 2, 3]:
        xml_txt = fetch(f"https://www.indiehackers.com/sitemaps/ih-sitemap-{i}.xml")
        for m in re.finditer(r"<url>(.*?)</url>", xml_txt, re.S):
            blk = m.group(1)
            loc = re.search(r"<loc>(.*?)</loc>", blk)
            mod = re.search(r"<lastmod>(.*?)</lastmod>", blk)
            if not loc or not mod:
                continue
            u = loc.group(1).strip()
            d = mod.group(1).strip()[:10]
            if "/post/" not in u:
                continue
            if START_DATE <= d <= END_DATE:
                urls.append((d, u))
    print(f"[IH] Total Oct-Dec 2026 /post/ URLs in sitemaps: {len(urls)}", flush=True)
    # Pre-filter by slug keywords
    filtered = [(d, u) for d, u in urls if SLUG_REV_REGEX.search(u.split("/post/")[-1])]
    # Deduplicate by URL
    seen = set()
    uniq = []
    for d, u in filtered:
        if u not in seen:
            seen.add(u)
            uniq.append((d, u))
    print(f"[IH] Candidate revenue/milestone slugs: {len(uniq)}", flush=True)
    return uniq


def parse_ih_post(item):
    lastmod, url = item
    page = fetch(url)
    if not page:
        return None, []

    x_links = X_URL_REGEX.findall(page)

    ld_blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
    title = ""
    author = "Indie Hacker"
    pub_date = lastmod
    body_text = ""

    for blk in ld_blocks:
        try:
            obj = json.loads(blk)
            if isinstance(obj, list):
                obj = obj[0] if obj else {}
            if obj.get("@type") in ("BlogPosting", "Article", "DiscussionForumPosting"):
                title = html.unescape(obj.get("headline") or "").strip()
                dp = (obj.get("datePublished") or "")[:10]
                if dp:
                    pub_date = dp
                auth = obj.get("author")
                if isinstance(auth, dict):
                    author = auth.get("name") or author
                elif isinstance(auth, list) and auth and isinstance(auth[0], dict):
                    author = auth[0].get("name") or author
                body_text = html.unescape(obj.get("articleBody") or obj.get("description") or "").strip()
                break
        except Exception:
            pass

    if not title:
        mt = re.search(r"<title>(.*?)</title>", page, re.S)
        if mt:
            title = html.unescape(mt.group(1)).replace(" - Indie Hackers", "").strip()

    if not body_text:
        md = re.search(r'<meta[^>]+name="description"[^>]+content="(.*?)"', page, re.S)
        if md:
            body_text = html.unescape(md.group(1)).strip()

    # Also try extracting post content paragraphs from HTML if articleBody is short
    if len(body_text) < 250:
        paras = re.findall(r"<p[^>]*>(.*?)</p>", page, re.S)
        clean_p = []
        for p in paras:
            t = html.unescape(re.sub(r"<[^>]+>", " ", p))
            t = re.sub(r"\s+", " ", t).strip()
            if len(t) > 35 and "cookie" not in t.lower() and "sign up" not in t.lower():
                clean_p.append(t)
        if clean_p:
            body_text = "\n".join(clean_p[:15])

    # Strictly enforce datePublished within last 2 months!
    if not (START_DATE <= pub_date <= END_DATE):
        return None, x_links

    full = f"{title}\n{body_text}"
    if not re.search(r'(\$\s?\d|€\s?\d|£\s?\d|\bmrr\b|\barr\b|\brevenue\b|\bprofit\b|\bpaying customer|\bpaying user)', full, re.I):
        return None, x_links

    rev_m = BODY_REV_REGEX.search(title) or BODY_REV_REGEX.search(body_text[:2000])
    post_id = url.rstrip("/").split("-")[-1]
    return {
        "id": f"ih_{post_id}",
        "platform": "Indie Hackers",
        "subplatform": "Indie Hackers",
        "title": title,
        "author": author,
        "date": pub_date,
        "url": url,
        "score": 0,
        "comments": 0,
        "revenue_match": rev_m.group(0).strip() if rev_m else "",
        "body": body_text[:4000],
    }, x_links


def main():
    candidates = collect_sitemap_urls()
    # Cap at 260 most recent/relevant candidates to keep runtime fast (~30-45s)
    candidates.sort(key=lambda x: x[0], reverse=True)
    to_fetch = candidates[:260]

    results = []
    all_x = set()
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(parse_ih_post, item) for item in to_fetch]
        for idx, fut in enumerate(as_completed(futs), 1):
            rec, xls = fut.result()
            all_x.update(xls)
            if rec:
                results.append(rec)
            if idx % 50 == 0:
                print(f"[IH] Fetched {idx}/{len(to_fetch)} -> kept={len(results)}", flush=True)

    results.sort(key=lambda x: x["date"], reverse=True)
    (OUT_DIR / "indiehackers_raw.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "x_links_from_ih.json").write_text(json.dumps(sorted(all_x), indent=2), encoding="utf-8")
    print(f"\n[IH DONE] Saved {len(results)} posts and {len(all_x)} X links.", flush=True)


if __name__ == "__main__":
    main()
