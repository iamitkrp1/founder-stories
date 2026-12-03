import urllib.request
import urllib.parse
import json
import re
import math
import time
import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
START_DATE = "2026-10-03"
END_DATE = "2026-12-03"

TWEET_ID_RE = re.compile(r'https?://(?:x|twitter)\.com/([A-Za-z0-9_]+)/status/(\d+)')

REV_REGEX = re.compile(
    r'(\$\s?\d[\d,]*(?:\.\d+)?\s*(?:k|m|K|M)?\s*(?:/\s*(?:mo|month|yr|year|wk|week|day)|mrr|arr|revenue|profit|sales|gross|net|monthly|per month|a month|in revenue|in sales|in [A-Z][a-z]+|earned|made|sold)?|'
    r'€\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?|'
    r'£\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?|'
    r'\b\d[\d,]*(?:\.\d+)?\s*(?:k|K)\s*(?:mrr|arr)\b|'
    r'\b(mrr|arr|profitable|paying customers|paying users|subscribers|stripe|revenue|profit|sales|sold for)\b)',
    re.IGNORECASE,
)


def calc_token(tweet_id: str) -> str:
    # Standard Twitter syndication widget token formula: ((id / 1e15) * pi).toString(36).replace(/(0+|\.)/g, '')
    val = (int(tweet_id) / 1e15) * math.pi
    # Convert float to base36 string approximation
    chars = "0123456789abcdefghijklmnopqrstuvwxyz"
    integer = int(val)
    frac = val - integer
    out = []
    if integer == 0:
        out.append("0")
    else:
        n = integer
        while n > 0:
            out.append(chars[n % 36])
            n //= 36
        out.reverse()
    frac_out = []
    for _ in range(10):
        frac *= 36
        d = int(frac)
        frac_out.append(chars[d])
        frac -= d
    s = "".join(out) + "".join(frac_out)
    return re.sub(r'0+', '', s) or "4c2mmul6mnh"


def fetch_tweet(item):
    handle_hint, tid = item
    tok = calc_token(tid)
    url = f"https://cdn.syndication.twimg.com/tweet-result?id={tid}&lang=en&token={tok}"
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=12) as r:
            d = json.loads(r.read().decode("utf-8", errors="ignore"))
    except Exception:
        return None

    if not isinstance(d, dict) or d.get("__typename") not in ("Tweet", None):
        if "text" not in d:
            return None
    text = (d.get("text") or "").strip()
    if not text:
        return None

    created_raw = d.get("created_at") or ""
    # Usually ISO format like 2026-11-17T15:28:40.000Z
    pub_date = ""
    if re.match(r"^\d{4}-\d{2}-\d{2}", created_raw):
        pub_date = created_raw[:10]
    else:
        try:
            dt = datetime.datetime.strptime(created_raw, "%a %b %d %H:%M:%S %z %Y")
            pub_date = dt.strftime("%Y-%m-%d")
        except Exception:
            pass

    if not (START_DATE <= pub_date <= END_DATE):
        return None

    user = d.get("user") or {}
    screen_name = user.get("screen_name") or handle_hint
    display_name = user.get("name") or screen_name
    favs = d.get("favorite_count") or 0
    replies = d.get("conversation_count") or 0

    # Expand shortened t.co URLs if available in entities
    for uo in (d.get("entities") or {}).get("urls") or []:
        if uo.get("url") and uo.get("expanded_url"):
            text = text.replace(uo["url"], uo["expanded_url"])

    # Also grab parent/quoted tweet context if present
    qt = d.get("quoted_tweet")
    if isinstance(qt, dict) and qt.get("text"):
        text += f"\n\n[Quoted @{qt.get('user', {}).get('screen_name', '')}]: {qt.get('text')}"

    rev_m = REV_REGEX.search(text)
    if not rev_m:
        return None

    first_line = text.split("\n")[0].strip()
    title = first_line[:115] + ("..." if len(first_line) > 115 else "")

    return {
        "id": f"x_{tid}",
        "platform": "X (Twitter)",
        "subplatform": f"@{screen_name}",
        "title": title,
        "author": f"{display_name} (@{screen_name})",
        "date": pub_date,
        "url": f"https://x.com/{screen_name}/status/{tid}",
        "score": favs,
        "comments": replies,
        "revenue_match": rev_m.group(0).strip(),
        "body": text[:4000],
    }


def main():
    all_links = set()
    for fn in RAW_DIR.glob("x_links_from_*.json"):
        try:
            for u in json.loads(fn.read_text(encoding="utf-8")):
                all_links.add(u)
        except Exception:
            pass

    # Extract unique (handle, tweet_id) pairs
    by_id = {}
    for u in all_links:
        m = TWEET_ID_RE.search(u)
        if m:
            by_id[m.group(2)] = m.group(1)

    print(f"[X] Found {len(by_id)} unique X status IDs across scraped platforms. Verifying via syndication API...", flush=True)

    results = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fetch_tweet, (h, tid)) for tid, h in by_id.items()]
        for fut in as_completed(futs):
            rec = fut.result()
            if rec:
                results.append(rec)

    results.sort(key=lambda x: (x["score"], x["date"]), reverse=True)
    (RAW_DIR / "x_raw.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[X DONE] Verified {len(results)} Oct-Dec 2026 X posts with revenue/profit mentions!", flush=True)
    for r in results[:15]:
        print(f"  {r['date']} | {r['subplatform']} | likes={r['score']} | {r['title'][:75]}", flush=True)


if __name__ == "__main__":
    main()
