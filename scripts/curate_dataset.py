import json
import shutil
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "posts.json"

# Copy ih_enriched.json from scratch if present so project folder is self-contained
scratch_ih = Path(r"C:\Users\amit\.gemini\antigravity\brain\cbd66b01-ecca-4fa5-9c6e-faf4d74ac00f\scratch\ih_enriched.json")
local_ih_enriched = RAW / "ih_enriched.json"
if scratch_ih.exists() and not local_ih_enriched.exists():
    shutil.copy2(scratch_ih, local_ih_enriched)

def load_map(fn):
    p = RAW / fn
    if not p.exists():
        return {}
    data = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {item["id"]: item for item in data}
    return data

rd = load_map("reddit_raw.json")
x = load_map("x_raw.json")
ih = load_map("indiehackers_raw.json")
ih_enr = load_map("ih_enriched.json")
hn = load_map("hn_raw.json")
yt = load_map("youtube_raw.json")
dv = load_map("devto_raw.json")
md = load_map("medium_raw.json")
ms = load_map("mastodon_raw.json")

ALL_RAW = {}
for m in (rd, x, ih, hn, yt, dv, md, ms):
    ALL_RAW.update(m)

# Hand-audited, verified Oct 3 – Dec 3, 2026 genuine tech/AI/SaaS/app profit cases
# Tuple format: (id, revenue_badge, est_monthly_usd, category, built_with_ai, custom_summary, custom_title_or_None)
CURATED = [
    # ===================== REDDIT =====================
    ("reddit_1x0qkpi", "$286K/yr ($226K profit)", 23800, "Mobile App", False,
     "Solo developer built 6 organic mobile apps over 3.5 years with zero marketing and no employees (~30 min/day support), generating $286K revenue and $226K net profit last year ($700K lifetime).", None),
    ("reddit_1x1wqmq", "$200K gross ($42K/wk profit)", 50000, "Mobile App", False,
     "Solo app founder crossed $200K gross revenue since launching earlier in 2026, hitting $55K gross and ~$42K operating profit in a single week on $3.1K ad spend.", None),
    ("reddit_1xf170b", "$500K rev / 230+ B2B users", 41600, "AI / AI Wrapper", True,
     "Non-engineer solo founder built a niche B2B software product largely using AI over two years, scaling to 230+ high-value recurring paying customers with zero full-time employees.", None),
    ("reddit_1y1yd0f", "$40.1K MRR", 40100, "SaaS / Micro-SaaS", True,
     "Swokei—a cold outreach and automated website audit SaaS for web design agencies—reached $40.1K MRR; founder breaks down every marketing channel that drove growth.", None),
    ("reddit_1y4eft1", "$40K MRR", 40000, "AI / AI Wrapper", True,
     "3-person bootstrapped team grew an AI SEO assistant for small websites from launch to $15K MRR in May, $30K in October, and $40K+ MRR in November, primarily via Google search.", None),
    ("reddit_1xr1l28", "$18.2K MRR", 18200, "AI / AI Wrapper", True,
     "Solo founder grew Glitter AI (an AI-powered SOP / guide creation Scribe alternative) to $18.2K MRR after launching on r/SaaS and iterating closely with customers.", None),
    ("reddit_1xtkeor", "$11,180/mo (232 sales)", 11180, "SaaS / Micro-SaaS", False,
     "22-year-old solo founder started Getlead with $100 and grew it to $11,180 monthly revenue (232 sales, $1,519 best day) using cold outreach with his own tool, SEO, and ads.", None),
    ("reddit_1y7px27", "$117K YTD revenue", 10600, "Desktop / Mac App", False,
     "Indie Mac app developer generated $117K in YTD revenue across Mac utility apps and shares a step-by-step playbook on niche customer research and launching from $0.", None),
    ("reddit_1x3uagl", "$7.6K / 28d ($1,295 MRR)", 7591, "AI / AI Wrapper", True,
     "Solo dev of LoroNote—an offline on-device iOS/iPad speech-to-text app running Whisper Large V3 Turbo via custom Core ML—earned $7,591 in 28 days across 258 active subs and lifetime unlocks.", None),
    ("reddit_1yb03rm", "$6.2K MRR (85 studios)", 6200, "SaaS / Micro-SaaS", False,
     "Founder running a booking SaaS for yoga & pilates studios with 1 part-time contractor grew from $3.5K to $6.2K MRR across 85 paying studios.", None),
    ("reddit_1xok26o", "Sold for $30K ($6K/mo rev)", 6000, "Mobile App", False,
     "Indie developer built a multiplayer mobile game generating $6K/month ($42K total gross, ~$3K/mo take-home on a $50 server bill) and sold it for $30K on TrustMRR.", None),
    ("reddit_1y854vf", "$4,630 gross ($3,688 net) Mo 1", 4630, "Desktop / Mac App", False,
     "Solo dev launched Cloud Media Shrinker (Mac + iPhone iCloud video compressor) and earned $4,630 gross ($3,688 net) from 499 paid unlocks in its very first 29 days.", None),
    ("reddit_1ybksdv", "$3.1K MRR ($90K buyout offer)", 3100, "SaaS / Micro-SaaS", False,
     "Solo builder developed a niche customer feedback SaaS for small agencies on nights and weekends, growing to $3.1K MRR and receiving an unsolicited $90K acquisition offer.", None),
    ("reddit_1xv2wmg", "$3K MRR in 21–30 days", 3000, "AI / AI Wrapper", True,
     "Solo builder shipped an MVP with Claude Code, Supabase, and Cloudflare and scaled it to $3,000 MRR within its first month through aggressive distribution.", None),
    ("reddit_1xyg2q6", "€2.5K/mo (~250 subs)", 2700, "Dev Tool / API", False,
     "Indie developer built a simple developer API converting URLs/HTML to PDFs, generating ~€2,500/month across ~250 active subscriptions.", None),
    ("reddit_1xtjtc0", "$2,384 MRR (verified)", 2384, "Mobile App", False,
     "Solo iOS founder grew GainFrame (gym progress photo comparison app) to $2,384 verified MRR and analyzed every dollar of marketing attribution in SQLite.", None),
    ("reddit_1xygyvo", "$2K/month", 2000, "SaaS / Micro-SaaS", True,
     "Solo builder created a hyper-niche B2B invoice validation automation tool and reached $2,000/month after 6 months of persistence and direct outreach.", None),
    ("reddit_1y08vva", "$17K total (quit day job)", 2000, "SaaS / Micro-SaaS", True,
     "Solo founder turned a bootstrapped SaaS profitable ($17K USD revenue, enough to leave their day job) by keeping infra nearly free (Clerk, free-tier hosting) after early AI agent spend.", None),
    ("reddit_1y96ra0", "$1,518 MRR (311 subs)", 1518, "AI / AI Wrapper", True,
     "Follow-up technical stack breakdown from the solo dev of LoroNote (on-device AI transcription for iOS), now at $1,518 pure recurring MRR across 311 active subscriptions.", None),
    ("reddit_1y4gr9r", "$1,290/mo SaaS ($8.3K total)", 1290, "AI / AI Wrapper", True,
     "Ex-CTO left his job and launched ClimbX (an AI tool for growing on X), growing SaaS revenue to $1,290/mo and total solo founder income to $8,341/mo in October.", None),
    ("reddit_1xsrh2b", "$1,200 MRR", 1200, "AI / AI Wrapper", True,
     "Solo founder pivoted a sluggish $200 MRR marketing tool to an MCP-first / AI-agent-first interface, jumping rapidly to $1,200 MRR.", None),
    ("reddit_1xufiuf", "$1,133 MRR ($1,967 / 28d)", 1133, "Mobile App", False,
     "Solo dev built an iOS fear-of-flying subscription app grown 100% organically via TikTok, reaching $1,133 MRR ($1,967 in the last 28 days, $4,525 since April, 143 subs).", None),
    ("reddit_1xsm3db", "$1,000 MRR (beta)", 1000, "SaaS / Micro-SaaS", False,
     "Solo builder created niche software for nonprofits despite skepticism about the market, closing 3 contracts in beta to reach $1,000 MRR.", None),
    ("reddit_1y1b4z4", "$900 MRR in 2 weeks", 900, "SaaS / Micro-SaaS", False,
     "Founder launched a new SEO SaaS and scaled it to $900 MRR within two weeks after dialing in landing page conversion and Meta ad creatives.", None),
    ("reddit_1xubwkk", "€754 MRR (54 customers)", 820, "SaaS / Micro-SaaS", False,
     "Part-time solo dev running an education SaaS (~2 hours/week maintenance alongside a day job) grew to 54 paying customers and €754 MRR over 14 months.", None),
    ("reddit_1xmwtqh", "CA$3,190 (41 customers)", 800, "SaaS / Micro-SaaS", False,
     "Cloud engineer building a SaaS in the evenings documented every one of his first 41 paying customers across 17 countries, collecting CA$3,190 in ~3 months.", None),
    ("reddit_1x73p0m", "$10K revenue", 1000, "AI / AI Wrapper", True,
     "Solo dev built Blog2Video late nights after client work—a tool turning written blog posts into polished videos—generating $10K in revenue via word-of-mouth from writers.", None),
    ("reddit_1y7jlt0", "£543 MRR", 690, "SaaS / Micro-SaaS", False,
     "Solo builder spent two years grinding under £100 MRR before niching down tightly and jumping to £543 MRR in two weeks.", None),
    ("reddit_1xons1v", "$333 MRR + $300/mo ads", 633, "Mobile App", False,
     "Solo dev built Social Saver (iOS/Android video & photo saver) on the side, reaching 86 paid subscribers ($333 MRR) plus ~$300/mo ad revenue (~$633/mo total).", None),
    ("reddit_1y9hzn9", "$550 MRR (100% organic)", 550, "SaaS / Micro-SaaS", False,
     "Founder who quit their job a year ago reached $550 MRR entirely organically ($330 -> $300 -> $550 in recent months) and broke down funnel conversion and churn.", None),
    ("reddit_1xp7sw6", "$1.7K in first 5 days", 1700, "Desktop / Mac App", False,
     "Solo Mac developer launched FileOctopus, a power-user Finder alternative with split panes and pausable copies, making $1.7K in one-time license sales in its first 5 days.", None),
    ("reddit_1ya8z96", "$800 in 2 days", 800, "Web Platform / Tech", False,
     "Indie maker built toysunder.com (a focused holiday gift/affiliate discovery web app) in 3 days; it went viral on X and Reddit, earning $800+ in 2 days.", None),
    ("reddit_1xlfbt6", "$1,000 in 3 months", 333, "Web Platform / Tech", False,
     "Developer built a clean PDF-to-EPUB Kindle converter for his girlfriend, published it on reading subreddits, and crossed $1,000 total revenue within 3 months.", None),
    ("reddit_1xs92b9", "~$3K rev / ~189 subs", 375, "Mobile App", False,
     "Indie app developer closed in on $3,000 revenue (~189 active subs since Feb 2026) by targeting a specific job-critical niche rather than chasing virality.", None),
    ("reddit_1y51jpt", "$2,600 ARR ($217/mo)", 217, "AI / AI Wrapper", True,
     "Solo builder created a lip-reading silent dictation AI tool (Whisper-style for quiet libraries) and crossed $2,600 ARR purely by demoing in person to Claude Code users at cafes/libraries.", None),
    ("reddit_1xy9aer", "$215 MRR ($577 Mo 1)", 215, "SaaS / Micro-SaaS", False,
     "Developer built a personal-scratch-your-own-itch weekend web app, launched it without Stripe notifications, and came back to 15 paying customers ($577 gross / $215 MRR in month 1).", None),
    ("reddit_1y1d4m3", "$200 MRR + 4 LTDs", 200, "SaaS / Micro-SaaS", False,
     "Solo Next.js/Vercel dev built a dead-simple instant file-sharing link tool; now at 5,046 users, 1,000 visits/day (more from ChatGPT than Google), and $200 MRR.", None),
    ("reddit_1xvrkhl", "$1,000 first year", 150, "Browser Extension", True,
     "Part-time builder working a full-time office job crossed his first $1,000 with Wapes AI CRM, a Chrome extension CRM living directly inside WhatsApp Web.", None),
    ("reddit_1xvlfy3", "$302 rev ($236 net) / 3.5 mo", 86, "Browser Extension", False,
     "Indie dev monetized Locksy Pro, a Chrome extension adding password & biometric (Touch ID / Windows Hello) tab locking, earning $302.39 ($236.48 net) across 107 paid orders.", None),
    ("reddit_1xzsxgn", "Paying users (vibe-coded)", 150, "AI / AI Wrapper", True,
     "Non-developer built 5 apps after work using Claude and Cursor; 4 flopped with $0, while the 1 solving a real niche pain point landed paying subscribers.", None),
    ("reddit_1xwxe2n", "$100 MRR (Claude MVP)", 100, "Mobile App", True,
     "9-to-5 employee built an iOS app MVP in under 2 weeks with Claude (1 hr/day) and crossed $100 MRR after experimenting with organic short-form video formats.", None),
    ("reddit_1y9tskv", "$100+ MRR (1,600 users)", 100, "Web Platform / Tech", False,
     "Solo dev built a web video editing app exporting ~4,000 videos/month with 1,600 users, growing from $5 first payment to $100+ MRR organically.", None),
    ("reddit_1xva28b", "$250 first sub (2 wks)", 250, "AI / AI Wrapper", True,
     "Solo founder built an unlimited AI video generation and dubbing tool in 2 weeks and closed a $250/mo first paying customer within 4 days of promoting.", None),
    ("reddit_1xt668x", "$252.79 rev ($0 ad spend)", 125, "SaaS / Micro-SaaS", False,
     "Solo SaaS founder crossed $252.79 gross revenue from 11 paying customers across 5 countries with $0 spent on ads.", None),
    ("reddit_1xqdll7", "$1,000 rev (64 paying)", 250, "SaaS / Micro-SaaS", True,
     "Solo founder grew SeoLoupe (website SEO + LLM search visibility tool) to 3,282 users, 64 paying customers, and $1,000 revenue in 4 months.", None),

    # ===================== X (TWITTER) =====================
    ("x_2125220184948699631", "$5,000,000 ARR (bootstrapped)", 416667, "SaaS / Micro-SaaS", False,
     "Nevo David announced open-source social media scheduler Postiz hit $5M ARR 100% bootstrapped—adding $2M ARR in a single month driven by creator/influencer marketing.", None),
    ("x_2117649391729414175", "$3,000,000 MRR", 3000000, "Web Platform / Tech", False,
     "Founder Tyler Denk shared beehiiv crossed $3M MRR ($0->$1M in 36 mo, $1M->$2M in 16 mo, $2M->$3M in 9 mo), adding $100K MRR every ~2.5 weeks.", None),
    ("x_2117694259558293692", "$150K/mo rev (~$300/mo core cost)", 150000, "AI / AI Wrapper", True,
     "Pieter Levels revealed his solo portfolio (20,000 paying customers, 252M visitors/yr) dropped core infra costs to ~$300/mo (~$8K/mo incl. GPUs on $150K/mo revenue) by vibe-coding replacements for $25K/mo in SaaS tools.", None),
    ("x_2116518324687573484", "$107,142 in October 2026", 107142, "SaaS / Micro-SaaS", True,
     "Solo builder Marc Lou published his full October 2026 revenue breakdown totaling $107,142 across his indie portfolio: TrustMRR ($42.5K), DataFast ($31.1K), Ship or Die ($19K), CodeFast ($4.1K), MailCheap ($2K), ShipFast ($1.7K).", None),
    ("x_2119088191495938521", "$1,000,000 ARR", 83333, "AI / AI Wrapper", True,
     "3-person team behind Boat.dev (cloud computers for AI agents) reached $1M ARR in 22 months across 6 pivots—surging from $200K to $1M ARR in a single month.", None),
    ("x_2125587682013093902", "$69K MRR (CAD)", 50000, "SaaS / Micro-SaaS", False,
     "Indie founder Jack Friks announced his solo social media cross-posting startup Post Bridge broke past $69K MRR during Black Friday week.", None),
    ("x_2126486764886134994", "$50K monthly revenue", 50000, "SaaS / Micro-SaaS", True,
     "Founder Nic Mauro shared that Virlo (TikTok/short-form viral trend tracker) crossed $50K in monthly revenue in November 2026.", None),
    ("x_2125605642735935728", "$45K MRR (signups closed)", 45000, "SaaS / Micro-SaaS", True,
     "Filip Panoski grew Bazzly (automated Reddit marketing SaaS) from $42K to $45K MRR in one week even after closing public signups, driven by upgrades and waitlist demand.", None),
    ("x_2118357702808137946", "$0 -> $30K MRR", 30000, "SaaS / Micro-SaaS", False,
     "After 7 years of failed side projects, indie dev Filip Panoski scaled his B2B SaaS from $0 to $30K MRR (later $45K MRR) and shared his exact validation and pricing playbook.", None),
    ("x_2125569468453584930", "$33,500 MRR", 33500, "Dev Tool / API", False,
     "Solo founder Dmytro Krasun shared transparent numbers on ScreenshotOne.com (a developer screenshot API doing $33.5K MRR, honestly unpacking a dip from $36K MRR).", None),
    ("x_2125919752631796083", "$28K + $3.5K MRR", 31500, "AI / AI Wrapper", True,
     "Marc Lou compared unit economics and retention across two solo products: DataFast web analytics ($28,000 MRR) vs. his new AI-built newsletter platform MailCheap ($3,500 MRR).", None),
    ("x_2126686564478796160", "$20K in 3 days", 20000, "AI / AI Wrapper", True,
     "London dev Frederick James quit his full-time job and launched slideshow.sh—an AI TikTok slideshow agent running on Claude Code/Codex ($99 one-time)—making $20K in 3 days.", None),
    ("x_2125175124907159730", "$10M exits / $1M/mo portfolio", 200000, "SaaS / Micro-SaaS", False,
     "Serial indie maker Tibo (built & sold Tweet Hunter and Taplio for $10M; now running a $1M/month SaaS portfolio) laid out his stage-by-stage $0 to $200K MRR growth blueprint.", None),
    ("x_2126370909510648278", "$22K organic sales (3 mo)", 7333, "Web Platform / Tech", False,
     "Solo founder Ayush Soni bootstrapped Niblet (heyniblet.com), a connected desktop pixel display showing live scores, trains, and weather, crossing $22K in organic sales in 3 months.", None),
    ("x_2108212665587839013", "+$7,000/mo profit saved", 7000, "SaaS / Micro-SaaS", False,
     "Bootstrapped SaaS founder Simon Høiberg migrated off AWS ($7,800/mo) to Hetzner (~$300/mo + $68 AWS), instantly adding +$7,000/month straight to bottom-line profit.", None),
    ("x_2125714016131498379", "$5K MRR in <1 month", 5000, "AI / AI Wrapper", True,
     "Founder Elie Steinbock broke $5K MRR with open-source AI agent app Rakazo (@rakazobot) in under a month of monetization, targeting $100K ARR by New Year.", None),
    ("x_2123061671090639332", "$3K MRR (MailCheap.AI)", 3000, "AI / AI Wrapper", True,
     "Marc Lou's MailCheap.AI crossed $3K MRR even after rejecting ~40% of new signups to protect long-term email deliverability.", None),
    ("x_2119757141787787609", "$1,000,000 acquisition", 83333, "SaaS / Micro-SaaS", False,
     "First 7-figure acquisition closed on TrustMRR: a ~1-year-old bootstrapped GTM startup sold for $1,000,000 after drawing a dozen buyer offers.", None),
    ("x_2120744362606735488", "Sold for $10K + $250/listing", 1500, "Web Platform / Tech", False,
     "Indie maker Alexander Isora built a viral directory of Stripe alternatives, sold it for $10K, and monetized ongoing inbound demand via $250 paid listings on a fresh site.", None),

    # ===================== INDIE HACKERS =====================
    ("ih_1BjFvs2akwfIVjMGYO54", "$40K/month", 40000, "AI / AI Wrapper", True,
     "Rasty Turek built Vaultaire in just three weeks using AI coding agents and grew it to $40K in monthly sales, sharing his lessons on pricing and user acquisition.", None),
    ("ih_9bnHhLgousQp34XsRPyN", "$70K revenue", 15000, "SaaS / Micro-SaaS", True,
     "Founder behind MediaFast generated $70K from Reddit marketing (after 6 suspensions and 4 price experiments) and broke down 5 lessons before launching v3.", None),
    ("ih_uEEayMJ4e3Z0pvpI7mBF", "$64K revenue", 12000, "AI / AI Wrapper", True,
     "After getting banned on Reddit for answering tool recommendations, this builder created a subreddit-matching & post-drafting SaaS that generated $64K before its public launch.", None),
    ("ih_13QkMY561jAQxsiA0LSg", "$12K/month portfolio", 12000, "SaaS / Micro-SaaS", False,
     "Rakesh Nakrani used cashflow from a bootstrapped agency to fund an independent software product portfolio now generating $12K/month.", None),
    ("ih_j5pMaED5FEbKw8qmeyj9", "$9.5K MRR in 2 months", 9500, "SaaS / Micro-SaaS", False,
     "Panche Isajeski built an initial tool that failed, pivoted, relaunched from scratch, and scaled to $9.5K MRR within two months.", None),
    ("ih_4MO7Xzu2TpNOY2BkAnVa", "$8K/month (8th project)", 8000, "Web Platform / Tech", False,
     "Mallory Tran's eighth indie web project reached $8,000/month in revenue after finally building a product where she herself was a real daily paying-grade customer.", None),
    ("ih_ba8821e898", "$30K closed (AI ops)", 7500, "AI / AI Wrapper", True,
     "Founder put an AI agent stack in charge of outreach and operations, booking 38 calls and closing $30K in revenue—sharing the full technical setup.", None),
    ("ih_pwkmA2P52udXMBf5Yf0S", "$4,160 MRR (58 paying)", 4160, "SaaS / Micro-SaaS", False,
     "heyrepli published transparent, unrounded monthly numbers: 831 signups, 58 paying customers, and $4,160 MRR—plus what happened when they cut a second platform.", None),
    ("ih_b739f0f24e", "$4,057 MRR (up from $1.8K)", 4057, "SaaS / Micro-SaaS", False,
     "Indie maker more than doubled combined product MRR from $1,839 to $4,057 in 5 months with zero ads and zero pivots by shifting focus from coding to distribution.", None),
    ("ih_ahZRFo0f8olFLpMk6Mkf", "$2,890 MRR (41 paying)", 2890, "SaaS / Micro-SaaS", False,
     "Transparent Indie Hackers revenue update (587 signups, 41 paying customers, $2,890 MRR) detailing how segmenting 546 non-converters unlocked conversion gains.", None),
    ("ih_DzLKU8dZdbKAm5Co4JAx", "500 active subscriptions", 2500, "AI / AI Wrapper", True,
     "Solo founder running an AI SaaS with 500 paying subscribers breaks down the unit economics behind testing a $36.75 AppSumo lifetime deal.", None),
    ("ih_iFYZRmc55yVv7kDH7ZYY", "$835/week ($29 listings)", 3340, "Web Platform / Tech", False,
     "Indie directory builder hit a record $835 net week via Polar from 28 paid $29 launch listings with zero discount codes.", None),
    ("ih_XHPgZpvwWhpVf0PeKY3P", "$10K+ across 12 apps", 1000, "Desktop / Mac App", False,
     "Solo developer behind StoicSoft shipped 12 paid desktop apps in 10 months, passing $10,000 in combined revenue and sharing 10 hard-won lessons.", None),
    ("ih_JoPUMYLwGlrnDngjA8BL", "$10,000 sales ($8,050 net)", 2500, "SaaS / Micro-SaaS", False,
     "Indie founder published an exact real-world accounting breakdown showing how $10,000 in gross software sales netted $8,050 in the bank after fees, refunds, and reserves.", None),
    ("ih_7JVyAWj2cw8XaLpge0Rt", "$500 MRR in 2 months", 500, "AI / AI Wrapper", True,
     "Solo maker built an AI tool that finds trending topics, drafts posts with AI, and publishes to 11 networks—reaching $500 MRR in 2 months.", None),
    ("ih_rG32UM3G6UAikaNDRrzz", "$400+ revenue (Month 1)", 400, "Web Platform / Tech", False,
     "Atta launched MacBase, a curated directory for Mac apps, reaching 563 listed apps, 670 makers, and $400+ revenue in its very first 30 days.", None),
    ("ih_vRt9aySaXyQzqdDOrLBb", "$1K rev (listed for $30K)", 500, "Web Platform / Tech", False,
     "Founder of NoonLaunch (a SaaS launch platform) doubled monthly revenue from $500 to $1,000 over 9 months and shared the exact playbook (later listing it for $30K on TrustMRR).", None),
    ("ih_wuK2J3riHxwe88I2mkrG", "3 paying users in 7 days", 100, "AI / AI Wrapper", True,
     "Founder of founderdive (monitors Reddit, X, and IH for high-intent buyers and drafts replies) went from 5 months at $0 to 3 strangers paying in a single week.", None),

    # ===================== HACKER NEWS =====================
    ("hn_50303984", "20 yrs profitable (766M files)", 50000, "SaaS / Micro-SaaS", False,
     "Two brothers running Zamzar (bootstrapped online file conversion SaaS) celebrated 20 profitable years without VC funding, having processed 766M+ files.", None),
    ("hn_50293829", "$600K ARR micro-SaaS", 50000, "SaaS / Micro-SaaS", False,
     "Founder of Bluemate (bluemate.nl), a bootstrapped micro-SaaS generating $600K ARR, posted on HN about hiring a founding engineer for its next chapter.", None),
    ("hn_50338261", "$20K MRR (solo dev tool)", 20000, "Dev Tool / API", False,
     "Solo developer Andris Reinman detailed the long bootstrapped journey taking EmailEngine (self-hosted email API software) to $20,000 MRR.", None),
    ("hn_comment_50293624", "$4,000 MRR (vibe-coded)", 4000, "AI / AI Wrapper", True,
     "HN builder shiz92 shared how they 'vibe coded' a niche analytics SaaS using Claude ($200/mo x 4 months) + a bare-metal Hetzner server, scaling it to $4,000 MRR in a low-competition niche.",
     "Vibe-coded a niche analytics SaaS to $4,000 MRR on Hetzner (Ask HN Builder Reply)"),
    ("hn_50107335", "$3,000/mo ($500/mo x 6)", 3000, "SaaS / Micro-SaaS", False,
     "Solo founder raised their SaaS price 5x—from $99/mo to $500/mo—and watched paying customers grow from 2 to 6 ($3,000 MRR) with higher quality buyers.", None),
    ("hn_comment_50311023", "€2,000+/month", 2150, "Web Platform / Tech", False,
     "Maker Bruno Bernardino shared in Ask HN that Uruky (a European Kagi-style clean search alternative built with his wife) has been making €2,000+/month for several months.",
     "Uruky (European search alternative) making €2K+/month (Ask HN Builder Reply)"),
    ("hn_comment_50300346", "$1,000+/mo GMV", 1000, "Web Platform / Tech", False,
     "Indie maker built Lokobee.com, a DoorDash-style local restaurant food ordering platform driving more traffic to some restaurants than Uber Eats with $1,000+/mo GMV.",
     "Lokobee local restaurant ordering site doing $1K+/mo GMV (Ask HN Builder Reply)"),
    ("hn_comment_50327769", ">$500/mo (29% return)", 600, "Dev Tool / API", False,
     "Former enterprise trading-systems engineer built a personal algorithmic trading software system delivering 29% annual return (>$500/month) and spun out an open-source AI harness.",
     "Solo algorithmic trading system yielding >$500/mo (Ask HN Builder Reply)"),
    ("hn_50635126", "$487 MRR in 3 days", 487, "SaaS / Micro-SaaS", False,
     "Solo founder launched a client-document collection tool for accountants with zero audience and zero ad budget, hitting $487 MRR in 3 days through helpful community outreach.", None),
    ("hn_50604007", "Exited to Expedia & rebuilt", 2000, "Mobile App", False,
     "Creator of FlightTrack (bestselling iOS flight tracker built as a side project that let him quit his day job and sell to Expedia) rewrote and relaunched the app from scratch.", None),
    ("hn_comment_50345483", "$140 Mo 1 ($39 MRR)", 140, "Web Platform / Tech", False,
     "Solo builder grew Buildside.app (React/Node/AWS build-in-public founder network) to 520+ users in 2 months and earned $140 in its first month of monetization.",
     "Buildside.app grew to 520+ users and $140 in month 1 (Show Micro-SaaS HN)"),

    # ===================== YOUTUBE =====================
    ("yt_E_z1t_Iw9jM", "$120K/month (3 apps)", 120000, "AI / AI Wrapper", True,
     "Solo founder George scaled Wrestle.ai plus two sister boxing and fitness AI apps from $17K/mo to nearly $120K/month ($117K in 28 days) using creator/influencer marketing only—$0 paid ads.", None),
    ("yt_6otF6mgxzNs", "$50K/month", 50000, "Mobile App", False,
     "Broke college student Misha failed at several ideas, then built a focused peptide tracker mobile app and scaled it to $50,000/month via TikTok slideshows and UGC.", None),
    ("yt_267zDY2V-S4", "$100K in 3 months", 33333, "AI / AI Wrapper", True,
     "Bogdan—who never liked coding—used vibe coding to build GetEbook.ai (generates a full ebook in under 10 minutes), making $100,000 in its first 3 months.", None),
    ("yt_Ce_wXQ1BJjE", "$40K/month", 40000, "SaaS / Micro-SaaS", True,
     "After 7 years and 5 failed products at $0 MRR, developer Filip built Bazzly (automated Reddit SaaS marketing tool), fixed his 40% churn, and scaled it to $40K/month.", None),
    ("yt_eki8tifrNrI", "$1M+ total (solo, 8 apps)", 40000, "AI / AI Wrapper", True,
     "Sanskar from Bangalore skipped college, shipped 30+ small AI/utility apps solo with zero employees, and crossed $1M+ cumulative revenue across 8 profitable winners.", None),
    ("yt_VKCvJwOKdio", "~$2M ARR (4% churn)", 166000, "SaaS / Micro-SaaS", False,
     "MicroConf breakdown of a bootstrapped B2C writing SaaS reaching nearly $2M ARR with an unusually low 4% churn through frictionless UX and word-of-mouth.", None),
    ("yt_u3U65SIEWfg", "$15K/month (non-coder)", 15000, "AI / AI Wrapper", True,
     "Jonny had never written a line of code—using Claude Code and Codex, he rebuilt a simple app solo, partnered with one creator, and scaled it past $15K/month.", None),
    ("yt_6GkR6cx4IqA", "$14K MRR (side project)", 14000, "Mobile App", False,
     "Fractional CTO Kris spotted surging GLP-1/peptide demand and launched PeptIQ as a side project mobile app, growing it to $14,000/month recurring revenue.", None),
    ("yt_db-XcsgG_NY", "$3K/mo B2B AI SaaS", 30000, "AI / AI Wrapper", True,
     "Founder Oliver runs Bustem—an AI agent + human platform that detects and takes down brand copycats—charging $3,000/month per customer to high-value e-commerce brands.", None),
    ("yt_MVUWsJIktdA", "Profitable open-source AI SaaS", 10000, "AI / AI Wrapper", True,
     "Greg Isenberg interviews founder Elie Steinbock (Inbox Zero & Rakazo) on turning open-source AI tools into profitable recurring SaaS businesses.", None),

    # ===================== DEV.TO =====================
    ("devto_4972249", "$81K/month (CalBuddy)", 81000, "AI / AI Wrapper", True,
     "Case study of Tomer Cnaan, who localized the AI meal-photo calorie tracker concept specifically for Israel (CalBuddy) and scaled it to $81,000/month.", None),
    ("devto_4904157", "$13,894/mo median (25 AI biz)", 13894, "AI / AI Wrapper", True,
     "Data-backed analysis of 25 verified AI agent businesses reporting public Stripe MRR—showing a $13,894/month median, revenue ranges, and real operating margins.", None),
    ("devto_4875337", "$1K Day 1 / $10K in 10d", 30000, "AI / AI Wrapper", True,
     "Cited IndieLedger teardown of how solo developer Tony Dinh built TypingMind (a ChatGPT UI wrapper) and made $1,000 on day one and $10,000 within 10 days.", None),
    ("devto_4912883", "$500 on Day One", 15000, "AI / AI Wrapper", True,
     "Case study of indie builder Yihui launching a curated design/taste tool tailored for AI coding agents and pulling in $500 on its very first day live.", None),
    ("devto_4870984", "$500 in 23 days (69 sales)", 650, "Desktop / Mac App", False,
     "Solo developer Otabek made his first $500 selling two focused macOS utility apps in 23 days (69 sales, 1 refund), detailing exact channels and conversion lessons.", None),
    ("devto_4950022", "4 verified solo revenue patterns", 5000, "AI / AI Wrapper", True,
     "Developer audited publicly verified solo-founder Stripe dashboards (including profitable GPT/AI wrappers) and distilled the 4 repeatable business models actually generating profit.", None),
    ("devto_5006122", "First paid sales (AI-built)", 50, "Dev Tool / API", True,
     "Real experiment in autonomous software sales: an Obsidian plugin called Mapsmith converted 3 buyers from just 27 page views ($6 unlock) while 3 neighboring paid products sold 0.", None),

    # ===================== MEDIUM =====================
    ("medium_8061404619", "$10M ARR (solo, no VC)", 833333, "AI / AI Wrapper", True,
     "Case study of solo founder who had his job offer rescinded, built Chatbase (an AI chatbot wrapper for custom data), and bootstrapped it to $10M ARR without outside investors.", None),
    ("medium_8298305224", "$6M ARR (bootstrapped)", 500000, "SaaS / Micro-SaaS", False,
     "Breakdown of how bootstrapped form-builder Tally gives away 99% of its features free while monetizing power features to build a $6M/year profitable software business.", None),
    ("medium_9518624925", "$55K/month (0 employees)", 55000, "SaaS / Micro-SaaS", False,
     "Deep dive into how Arvid Kahl and Danielle Simpson built FeedbackPanda for online teachers, scaling it to $55,000/month with zero employees before a profitable exit.", None),
    ("medium_2957875348", "$0 -> $1,000 in 55 days", 1000, "SaaS / Micro-SaaS", False,
     "First-person solo founder breakdown by Pavan GK documenting how his product grew from $0 to $500 in 45 days and then doubled to $1,000 in the next 10 days.", None),
    ("medium_8252388178", "Profitable Mac apps (2x sales)", 600, "Desktop / Mac App", False,
     "Solo Mac app maker Otabek Abdiraimov shared real 20-day Black Friday revenue charts from his two paying macOS apps—proving a 55% discount doubled order volume but earned $7.96 less.", None),

    # ===================== MASTODON =====================
    ("mastodon_117712539112209019", "£8,000 Yr 1 (£750/mo)", 950, "Desktop / Mac App", False,
     "Indie software maker Amy Worrall (#BuildInPublic) shared open year-one revenue of £8,000 across two paid apps: Octavo (~£250/mo) and McKinley (~£500/mo).",
     "Year 1 open revenue: £8,000 across indie apps Octavo (£250/mo) & McKinley (£500/mo)"),
    ("mastodon_117713085034296346", "$86 in November", 86, "Mobile App", False,
     "Solo indie dev MartinTale shared a transparent #BuildInPublic monthly revenue update earning $86 in November from mobile app Snail Walk while awaiting App Store review on app #2.",
     "November indie app revenue update: $86 from Snail Walk (#BuildInPublic)"),
]

final_posts = []
seen_urls = set()
missing = []

for row in CURATED:
    pid, rev_badge, est_mrr, category, built_with_ai, summary, custom_title = row
    if pid not in ALL_RAW:
        missing.append(pid)
        continue
    raw = ALL_RAW[pid]
    url = raw["url"]
    if url in seen_urls:
        continue
    seen_urls.add(url)

    date = raw["date"]
    assert "2026-10-03" <= date <= "2026-12-03", f"Out of 2-month window: {pid} -> {date}"

    author = raw.get("author") or "Indie Founder"
    if pid in ih_enr and ih_enr[pid].get("author"):
        author = ih_enr[pid]["author"]

    title = custom_title or raw["title"]

    final_posts.append({
        "id": pid,
        "platform": raw["platform"],
        "subplatform": raw.get("subplatform") or raw["platform"],
        "title": title.strip(),
        "author": author.strip(),
        "date": date,
        "url": url,
        "revenue": rev_badge,
        "est_monthly_usd": est_mrr,
        "category": category,
        "built_with_ai": built_with_ai,
        "summary": summary.strip(),
        "score": raw.get("score") or 0,
        "comments": raw.get("comments") or 0,
    })

if missing:
    print("WARNING missing IDs:", missing)

# Default sort: platform order (Reddit, X, Indie Hackers, Hacker News, YouTube, Dev.to, Medium, Mastodon), then newest date & revenue
PLATFORM_ORDER = {
    "Reddit": 1,
    "X (Twitter)": 2,
    "Indie Hackers": 3,
    "Hacker News": 4,
    "YouTube": 5,
    "Dev.to": 6,
    "Medium": 7,
    "Mastodon": 8,
}
final_posts.sort(key=lambda p: (PLATFORM_ORDER.get(p["platform"], 99), -p["est_monthly_usd"], p["date"]))

payload = {
    "meta": {
        "generated_at": "2026-12-03",
        "window_start": "2026-10-03",
        "window_end": "2026-12-03",
        "total_posts": len(final_posts),
        "platforms": dict(Counter(p["platform"] for p in final_posts)),
        "categories": dict(Counter(p["category"] for p in final_posts)),
    },
    "posts": final_posts,
}

OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
JS_OUT = ROOT / "data" / "posts.js"
JS_OUT.write_text("window.FOUNDER_STORIES_DATA = " + json.dumps(payload, indent=2, ensure_ascii=False) + ";\n", encoding="utf-8")
print(f"SUCCESS: Wrote {len(final_posts)} verified posts to {OUT} and {JS_OUT}")
print("By platform:", payload["meta"]["platforms"])
print("By category:", payload["meta"]["categories"])
print("AI-built / AI-product count:", sum(1 for p in final_posts if p["built_with_ai"]))
