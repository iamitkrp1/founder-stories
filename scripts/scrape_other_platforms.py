import urllib.request
import urllib.parse
import gzip
import json
import re
import html
import datetime
import email.utils
import xml.etree.ElementTree as ET
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = "2026-10-03"
END_DATE = "2026-12-03"

REV_REGEX = re.compile(
    r'(\$\s?\d[\d,]*(?:\.\d+)?\s*(?:k|m|K|M)?\s*(?:/\s*(?:mo|month|yr|year)|mrr|arr|revenue|profit|sales|monthly|per month|a month)?|'
    r'€\s?\d[\d,]*(?:\.\d+)?\s*(?:k|K)?|'
    r'\b\d[\d,]*(?:\.\d+)?\s*(?:k|K)\s*(?:mrr|arr)\b|'
    r'\b(mrr|arr|revenue|profitable|first dollar|paying customers|paying users|bootstrapped|sold my)\b)',
    re.IGNORECASE,
)

X_URL_REGEX = re.compile(r'https?://(?:x|twitter)\.com/[A-Za-z0-9_]+/status/\d+')


def fetch(url):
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


def scrape_devto():
    tags = ["indiehackers", "saas", "buildinpublic", "startup", "showdev", "entrepreneur", "ai", "webdev", "makers", "microsaas"]
    seen = {}
    x_links = set()

    for tag in tags:
        for page in [1, 2, 3]:
            try:
                url = f"https://dev.to/api/articles?tag={tag}&per_page=100&page={page}"
                arts = json.loads(fetch(url))
            except Exception as e:
                print(f"[Dev.to] err {tag} p{page}: {e}", flush=True)
                break
            if not arts:
                break
            oldest = "9999-99-99"
            for a in arts:
                pub = (a.get("published_at") or "")[:10]
                if pub:
                    oldest = min(oldest, pub)
                if not (START_DATE <= pub <= END_DATE):
                    continue
                aid = a.get("id")
                title = (a.get("title") or "").strip()
                desc = (a.get("description") or "").strip()
                txt = f"{title}\n{desc}"
                if not REV_REGEX.search(txt):
                    continue
                if aid not in seen:
                    seen[aid] = {
                        "id": f"devto_{aid}",
                        "platform": "Dev.to",
                        "subplatform": f"#{tag}",
                        "title": title,
                        "author": (a.get("user") or {}).get("name") or (a.get("user") or {}).get("username") or "unknown",
                        "date": pub,
                        "url": a.get("url") or "",
                        "score": a.get("public_reactions_count") or 0,
                        "comments": a.get("comments_count") or 0,
                        "tags": a.get("tag_list") or [],
                        "body": desc,
                    }
            if oldest < START_DATE:
                break

    # Fetch full body_markdown for top 50 candidate Dev.to articles so we verify real revenue/profit
    cands = sorted(seen.values(), key=lambda x: x["score"], reverse=True)[:70]
    enriched = []
    for c in cands:
        aid = c["id"].replace("devto_", "")
        try:
            full_a = json.loads(fetch(f"https://dev.to/api/articles/{aid}"))
            bm = full_a.get("body_markdown") or ""
            for xl in X_URL_REGEX.findall(bm):
                x_links.add(xl)
            c["body"] = (c["body"] + "\n\n" + bm)[:4000]
            enriched.append(c)
        except Exception:
            enriched.append(c)

    print(f"[Dev.to] Kept {len(enriched)} candidate articles, {len(x_links)} X links", flush=True)
    return enriched, x_links


def scrape_medium():
    tags = [
        "indie-hackers", "micro-saas", "saas", "build-in-public",
        "solo-founder", "bootstrapping", "side-project", "solopreneur",
        "ai-startup", "microsaas", "indie-maker", "startup-lessons",
    ]
    seen = {}
    x_links = set()

    for tag in tags:
        try:
            rss = fetch(f"https://medium.com/feed/tag/{tag}")
            root = ET.fromstring(rss)
        except Exception as e:
            print(f"[Medium] err {tag}: {e}", flush=True)
            continue

        for it in root.findall(".//item"):
            link = (it.findtext("link") or "").split("?")[0]
            title = (it.findtext("title") or "").strip()
            pub_raw = it.findtext("pubDate") or ""
            try:
                dt = email.utils.parsedate_to_datetime(pub_raw)
                pub = dt.strftime("%Y-%m-%d")
            except Exception:
                continue
            if not (START_DATE <= pub <= END_DATE):
                continue

            # content:encoded or description
            content_el = it.find("{http://purl.org/rss/1.0/modules/content/}encoded")
            raw_html = content_el.text if content_el is not None and content_el.text else (it.findtext("description") or "")
            for xl in X_URL_REGEX.findall(raw_html):
                x_links.add(xl)
            body = html.unescape(re.sub(r"<[^>]+>", " ", raw_html))
            body = re.sub(r"\s+", " ", body).strip()

            creator_el = it.find("{http://purl.org/dc/elements/1.1/}creator")
            author = creator_el.text.strip() if creator_el is not None and creator_el.text else "Medium Author"

            if not REV_REGEX.search(f"{title}\n{body[:1500]}"):
                continue
            if link not in seen:
                seen[link] = {
                    "id": f"medium_{abs(hash(link)) % 10**10}",
                    "platform": "Medium",
                    "subplatform": f"#{tag}",
                    "title": title,
                    "author": author,
                    "date": pub,
                    "url": link,
                    "score": 0,
                    "comments": 0,
                    "body": body[:4000],
                }

    res = sorted(seen.values(), key=lambda x: x["date"], reverse=True)
    print(f"[Medium] Kept {len(res)} candidate articles, {len(x_links)} X links", flush=True)
    return res, x_links


def scrape_mastodon():
    instances = [
        ("hachyderm.io", "buildinpublic"),
        ("hachyderm.io", "indiehackers"),
        ("hachyderm.io", "indiedev"),
        ("mastodon.social", "buildinpublic"),
        ("mastodon.social", "indiehackers"),
        ("mastodon.social", "microsaas"),
        ("fosstodon.org", "buildinpublic"),
    ]
    seen = {}
    x_links = set()

    for host, tag in instances:
        try:
            url = f"https://{host}/api/v1/timelines/tag/{tag}?limit=40"
            posts = json.loads(fetch(url))
        except Exception as e:
            print(f"[Mastodon] err {host}/#{tag}: {e}", flush=True)
            continue

        for p in posts:
            pub = (p.get("created_at") or "")[:10]
            if not (START_DATE <= pub <= END_DATE):
                continue
            raw_c = p.get("content") or ""
            for xl in X_URL_REGEX.findall(raw_c):
                x_links.add(xl)
            txt = html.unescape(re.sub(r"<[^>]+>", " ", raw_c))
            txt = re.sub(r"\s+", " ", txt).strip()
            if not re.search(r'(\$\s?\d|€\s?\d|£\s?\d|\bmrr\b|\barr\b|\brevenue\b|\bprofitable\b|\bpaying customer)', txt, re.I):
                continue
            u = p.get("url") or ""
            if not u or u in seen:
                continue
            acct = p.get("account") or {}
            seen[u] = {
                "id": f"mastodon_{p.get('id')}",
                "platform": "Mastodon",
                "subplatform": f"#{tag}",
                "title": txt[:110] + ("..." if len(txt) > 110 else ""),
                "author": f"@{acct.get('acct') or acct.get('username')}",
                "date": pub,
                "url": u,
                "score": (p.get("favourites_count") or 0) + (p.get("reblogs_count") or 0),
                "comments": p.get("replies_count") or 0,
                "body": txt[:2000],
            }

    res = sorted(seen.values(), key=lambda x: x["score"], reverse=True)
    print(f"[Mastodon] Kept {len(res)} candidate posts, {len(x_links)} X links", flush=True)
    return res, x_links


def scrape_youtube_channels():
    # Well-known indie hacker / solo SaaS case study YouTube channels (official YouTube Atom feeds!)
    # Discover channel IDs from channel handles via fetching their channel page meta tag
    handles = [
        "@starterstory",
        "@MicroConf",
        "@marclou",
        "@GregIsenberg",
        "@BrettMalinowski",
        "@Superframeworks",
        "@IndieHackers",
        "@SimonHoiberg",
        "@tibo_maker",
    ]
    results = []
    x_links = set()

    for handle in handles:
        try:
            page = fetch(f"https://www.youtube.com/{handle}")
            m = re.search(r'"externalId":"(UC[A-Za-z0-9_-]+)"', page) or re.search(r'channel_id=(UC[A-Za-z0-9_-]+)', page)
            if not m:
                continue
            cid = m.group(1)
            feed = fetch(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid}")
            root = ET.fromstring(feed)
            ns = {
                "atom": "http://www.w3.org/2005/Atom",
                "yt": "http://www.youtube.com/xml/schemas/2015",
                "media": "http://search.yahoo.com/mrss/",
            }
            ch_name = root.findtext("atom:title", default=handle, namespaces=ns)
            for entry in root.findall("atom:entry", ns):
                pub = (entry.findtext("atom:published", default="", namespaces=ns))[:10]
                if not (START_DATE <= pub <= END_DATE):
                    continue
                vid = entry.findtext("yt:videoId", default="", namespaces=ns)
                title = (entry.findtext("atom:title", default="", namespaces=ns)).strip()
                desc = ""
                mg = entry.find("media:group", ns)
                if mg is not None:
                    desc = (mg.findtext("media:description", default="", namespaces=ns)).strip()
                for xl in X_URL_REGEX.findall(desc):
                    x_links.add(xl)
                if not re.search(r'(\$\s?\d|\d+k|\bmrr\b|\barr\b|\brevenue\b|\bprofit|\bapp\b|\bsaas\b|\bai\b)', f"{title}\n{desc[:800]}", re.I):
                    continue
                results.append({
                    "id": f"yt_{vid}",
                    "platform": "YouTube",
                    "subplatform": ch_name,
                    "title": title,
                    "author": ch_name,
                    "date": pub,
                    "url": f"https://www.youtube.com/watch?v={vid}",
                    "score": 0,
                    "comments": 0,
                    "body": desc[:3000],
                })
        except Exception as e:
            print(f"[YouTube] err {handle}: {e}", flush=True)

    results.sort(key=lambda x: x["date"], reverse=True)
    print(f"[YouTube] Kept {len(results)} candidate videos, {len(x_links)} X links", flush=True)
    return results, x_links


def main():
    devto, x1 = scrape_devto()
    medium, x2 = scrape_medium()
    mastodon, x3 = scrape_mastodon()
    yt, x4 = scrape_youtube_channels()

    (OUT_DIR / "devto_raw.json").write_text(json.dumps(devto, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "medium_raw.json").write_text(json.dumps(medium, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "mastodon_raw.json").write_text(json.dumps(mastodon, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "youtube_raw.json").write_text(json.dumps(yt, indent=2, ensure_ascii=False), encoding="utf-8")
    (OUT_DIR / "x_links_from_other.json").write_text(json.dumps(sorted(x1 | x2 | x3 | x4), indent=2), encoding="utf-8")
    print("\n[OTHER PLATFORMS DONE]", flush=True)


if __name__ == "__main__":
    main()
