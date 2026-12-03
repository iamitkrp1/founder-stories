import urllib.request
import gzip
import json
import re
import html
import time
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = "2026-10-03"
END_DATE = "2026-12-03"

# Broad pattern catching both solo-founder posts AND IH founder milestone coverage (which embeds original X posts!)
SLUG_REGEX = re.compile(
    r'(mrr|arr|revenue|profit|profitable|paying-customer|paying-user|first-dollar|first-sale|first-customer|'
    r'made-\d|hit-\d|reached-\d|crossed-\d|passed-\d|grew-to-\d|scaled-to-\d|from-0-to-\d|0-to-\d|'
    r'\d+k-|-\d+k\b|\d+m-|sold-my|sold-our|acquired|acquisition|exit|bootstrapped|making-\d|earning-\d|'
    r'generated-\d|stripe|solo-founder|gross-volume|in-sales|took-in|per-month|a-month|side-project|'
    r'micro-saas|microsaas|turned-a|built-a|i-built|built-an)',
    re.IGNORECASE,
)

REV_SLUG_PRIORITY = re.compile(
    r'(mrr|arr|revenue|profit|sales|gross-volume|took-in|passed-\d|hit-\d|crossed-\d|reached-\d|made-\d|'
    r'\d+k-|\d+-a-month|\d+-per-month|paying-customer|first-dollar|sold-|acquired|bootstrapped|solo-founder)',
    re.IGNORECASE,
)

X_URL_REGEX = re.compile(r'https?://(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+')
BODY_REV_REGEX = re.compile(
    r'(\$\s?\d[\d,]*(?:\.\d+)?\s*(?:k|m|K|M)?\s*(?:/\s*(?:mo|month|yr|year)|mrr|arr|revenue|profit|sales|monthly|per month|a month|in revenue|in sales|in [A-Z][a-z]+|gross|earned|made|sold)?|'
    r'€\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?\s*(?:/mo|mrr|arr|revenue|profit)?|'
    r'£\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?\s*(?:/mo|mrr|arr|revenue|profit)?|'
    r'\b\d[\d,]*(?:\.\d+)?\s*(?:k|K)\s*(?:mrr|arr)\b)',
    re.IGNORECASE,
)


def fetch(url, retries=3):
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
                return r.status, data.decode("utf-8", errors="ignore")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3.0 * (attempt + 1))
                continue
            return e.code, ""
        except Exception:
            time.sleep(1.5)
    return -1, ""


def main():
    existing_path = OUT_DIR / "indiehackers_raw.json"
    existing = json.loads(existing_path.read_text(encoding="utf-8")) if existing_path.exists() else []
    seen_urls = {p["url"] for p in existing}

    x_path = OUT_DIR / "x_links_from_ih.json"
    all_x = set(json.loads(x_path.read_text(encoding="utf-8")) if x_path.exists() else [])

    # Collect all Oct-Dec 2026 /post/ URLs from sitemaps
    urls = []
    for i in [1, 2, 3]:
        st, xml_txt = fetch(f"https://www.indiehackers.com/sitemaps/ih-sitemap-{i}.xml")
        if st != 200:
            continue
        for m in re.finditer(r"<url>(.*?)</url>", xml_txt, re.S):
            blk = m.group(1)
            loc = re.search(r"<loc>(.*?)</loc>", blk)
            mod = re.search(r"<lastmod>(.*?)</lastmod>", blk)
            if not loc or not mod:
                continue
            u = loc.group(1).strip()
            d = mod.group(1).strip()[:10]
            if "/post/" in u and START_DATE <= d <= END_DATE:
                slug = u.split("/post/")[-1]
                if REV_SLUG_PRIORITY.search(slug):
                    urls.append((d, u))

    # Deduplicate and skip already scraped
    uniq = []
    used = set(seen_urls)
    for d, u in sorted(urls, key=lambda x: x[0], reverse=True):
        if u not in used:
            used.add(u)
            uniq.append((d, u))

    print(f"[IH v2] Already have {len(existing)} posts. New high-priority revenue slugs to fetch: {len(uniq)}", flush=True)
    to_fetch = uniq[:220]

    added = 0
    consecutive_429 = 0
    for idx, (lastmod, url) in enumerate(to_fetch, 1):
        st, page = fetch(url)
        if st == 429:
            consecutive_429 += 1
            print(f"  [IH v2] 429 at {idx}, sleeping 5s...", flush=True)
            time.sleep(5)
            if consecutive_429 >= 5:
                print("  [IH v2] Stopping early due to rate limit.", flush=True)
                break
            continue
        if st != 200 or not page:
            continue
        consecutive_429 = 0

        for xl in X_URL_REGEX.findall(page):
            all_x.add(xl)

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
                    body_text = html.unescape(obj.get("articleBody") or obj.get("description") or "").strip()
                    break
            except Exception:
                pass

        if not title:
            mt = re.search(r"<title>(.*?)</title>", page, re.S)
            if mt:
                title = html.unescape(mt.group(1)).replace(" - Indie Hackers", "").strip()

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

        if START_DATE <= pub_date <= END_DATE:
            full = f"{title}\n{body_text}"
            if re.search(r'(\$\s?\d|€\s?\d|£\s?\d|\bmrr\b|\barr\b|\brevenue\b|\bprofit\b|\bpaying customer|\bpaying user)', full, re.I):
                rev_m = BODY_REV_REGEX.search(title) or BODY_REV_REGEX.search(body_text[:2000])
                post_id = url.rstrip("/").split("-")[-1]
                existing.append({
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
                })
                added += 1

        if idx % 25 == 0:
            print(f"[IH v2] Processed {idx}/{len(to_fetch)} -> added={added}, total_x={len(all_x)}", flush=True)
            # Save incrementally
            existing_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
            x_path.write_text(json.dumps(sorted(all_x), indent=2), encoding="utf-8")

        time.sleep(0.45)

    existing.sort(key=lambda x: x["date"], reverse=True)
    existing_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    x_path.write_text(json.dumps(sorted(all_x), indent=2), encoding="utf-8")
    print(f"\n[IH v2 DONE] Total IH posts: {len(existing)} (+{added}), Total X links: {len(all_x)}", flush=True)


if __name__ == "__main__":
    main()
