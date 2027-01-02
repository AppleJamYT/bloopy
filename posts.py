"""Finds hiring posts and vacancy pages, and checks favourite brands."""
import datetime, hashlib, json, os, re, time, urllib.error, urllib.parse, urllib.request
from prefs import BRANDS, BRAND_ROTATION, BRAND_QUERIES, CITIES, EXPORT, JOB_QUERIES, MAX_AGE_DAYS, MODEL_CALL, UNPAID, blocked, names, plain
from common import note

HIRING = (r"hiring|vacanc|we.?re looking|looking for (a|an)\b|join (our|the) team|job opening|open position|"
          r"apply (now|here|at|to)|send (your )?(cv|resume|portfolio)|intern(ship)? (opportunit|opening|position)")
# "design" and "studio" alone also match interior, graphic and software jobs
FASHION = r"fashion|womenswear|apparel|garment|textile|couture|atelier|clothing"
OFF_TOPIC = r"interior|graphic|\b[23]d\b|software|ui.?ux|jewel"
JOB_BOARDS = ["apna.co", "foundit.in", "shine.com", "glassdoor.co.in", "naukri.com", "internshala.com",
              "wellfound.com", "cutshort.io", "instahyre.com", "timesjobs.com", "freshersworld.com",
              "workindia.in", "in.fashionnetwork.com"]
SITES = ["linkedin.com/posts", "facebook.com", "instagram.com", *JOB_BOARDS]

def web(query, days, errors):
    from ddgs import DDGS
    try:
        limit = "d" if days <= 1 else "w" if days <= 7 else "m" if days <= 31 else "y"
        return DDGS().text(query, region="in-en", timelimit=limit, max_results=10)
    except Exception as e:
        if "no results" not in str(e).lower():
            errors.append(str(e)[:100])
            note("web search", e)
        return []
    finally:
        time.sleep(3)

def item(r, group):
    return {"group": group, "url": r["href"], "title": " ".join(r.get("title", "").split())[:120],
            "text": " ".join(r.get("body", "").split())[:500]}

INDIA = r"india|delhi|gurugram|gurgaon|noida|mumbai|bengaluru|bangalore|jaipur|hyderabad|kolkata|chennai|pune|ahmedabad"
# what a single vacancy's address looks like on each job board
BOARD_JOB = {"apna.co": r"/job/.", "foundit.in": r"/job/.", "shine.com": r"/jobs/.+\d{6,}",
             "glassdoor.co.in": r"/job-listing/.", "naukri.com": r"/job-listings-.",
             "internshala.com": r"/(job|internship)/detail/.", "wellfound.com": r"/jobs/\d+",
             "cutshort.io": r"/job/.", "instahyre.com": r"/job-\d+", "timesjobs.com": r"/job-detail/.",
             "freshersworld.com": r"/jobs/.+\d{5,}", "workindia.in": r"/jobs/[^/]+-\d{5,}",
             "in.fashionnetwork.com": r"/job/.|,\d{4,}\.html"}

def board(host):
    return next((b for b in BOARD_JOB if host == b or host.endswith("." + b)), None)

def is_listing(url):
    """A single hiring post or vacancy page. Profiles, home pages, blogs and search lists are not."""
    u = urllib.parse.urlparse(url)
    host, path = u.netloc.lower(), u.path.lower()
    if "instagram.com" in host:
        m = re.match(r"/(?:[^/]+/)?(?:p|reel)/([\w-]+)", u.path)
        return bool(m) and age_days(m[1]) <= MAX_AGE_DAYS
    if "facebook.com" in host:
        return bool(re.search(r"/(posts|videos|reel|permalink)/[\w.-]+|/share/(p/|r/|v/)?[\w-]+|/jobs/\d+", path)
                    or (re.search(r"(story|permalink)\.php", path) and "id=" in u.query))
    if "linkedin.com" in host:
        # fr.linkedin.com and other country sites list jobs abroad
        if host not in ("linkedin.com", "www.linkedin.com", "in.linkedin.com"):
            return False
        stamp = re.search(r"(?:activity|share|ugcpost)[-:](\d{19})", url.lower())
        if stamp and (time.time() - (int(stamp[1]) >> 22) / 1000) / 86400 > MAX_AGE_DAYS:
            return False
        return bool(re.search(r"/posts/.|/jobs/view/.|/feed/update/.", path))
    if board(host):
        return bool(re.search(BOARD_JOB[board(host)], path))
    # any other site: one named opening under a jobs or careers folder
    m = re.search(r"/(?:jobs?|careers?|openings?|vacancies|positions?|our-job-offers)/(?:.*/)?([^/]+)/?$", path)
    if not m or re.search(r"blog|article|search", path) or re.search(r"-(jobs|careers)$", m[1]):
        return False
    return bool(re.search(r"\d{4,}", m[1]) or (m[1].count("-") >= 2 and re.search(r"design|intern|assistant|stylist", m[1])))

def gone(url):
    """True if the page says the job is closed. Social posts and unreadable pages are kept."""
    if re.search(r"instagram\.com|facebook\.com|linkedin\.com/(posts|feed)", url):
        return False
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            page = r.read().decode(errors="ignore").lower()
        return any(c in page for c in ("no longer accepting applications", "this job has expired",
                                       "job is no longer available"))
    except urllib.error.HTTPError as e:
        return e.code in (404, 410)
    except Exception:
        return False

def age_days(code):
    """Age of an Instagram post: the date is encoded in its link."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    n = 0
    for ch in code[:11]:
        n = n * 64 + letters.index(ch)
    return (time.time() - ((n >> 23) + 1314220021721) / 1000) / 86400

def wanted(r):
    url = r.get("href") or ""
    if not url or not is_listing(url):
        return False
    title = r.get("title", "").lower()
    t = f"{title} {r.get('body', '')}".lower()
    # a job board's single listing is a vacancy even when it never says "hiring"
    hiring = HIRING + (r"|\bjobs?\b|\bintern" if board(urllib.parse.urlparse(url).netloc.lower()) else "")
    return bool(re.search(hiring, t) and re.search(FASHION, t)
                and not blocked(f"{title} {urllib.parse.urlparse(url).path}") and not re.search(OFF_TOPIC, f"{title} {url.lower()}") and not re.search(EXPORT, t)
                and not re.search(MODEL_CALL, t) and not re.search(UNPAID, t) and re.search(INDIA, f"{t} {url.lower()}"))

def site_posts(days, errors):
    out = []
    queries = [f"site:{s} hiring fashion designer {city}" for s in SITES for city, _ in CITIES]
    queries += [f"site:{s} hiring assistant designer womenswear India" for s in SITES]
    for q in queries + JOB_QUERIES:
        out += [item(r, "Posts and vacancy pages") for r in web(q, days, errors) if wanted(r)]
    return out

# three searches per brand, each covering several sites, to avoid being blocked
BRAND_SEARCHES = [
    "hiring designer India",
    "hiring designer (site:instagram.com OR site:linkedin.com OR site:facebook.com)",
    "jobs careers (site:apna.co OR site:foundit.in OR site:shine.com OR site:internshala.com OR site:workindia.in)",
]
PAUSE_SECONDS, MAX_PAUSES = 300, 3

def brand_search(days, errors, state):
    """Every favourite brand. Pauses when refused; brands missed last time go first."""
    todo = [(tier, number, handle, extra) for tier, brands in enumerate(BRANDS, 1)
            for number, (handle, extra) in enumerate(brands.items())
            if tier == 1 or not (number - datetime.date.today().toordinal()) % BRAND_ROTATION]
    start = next((i for i, t in enumerate(todo) if t[2] == state.get("next")), 0)
    todo = todo[start:] + todo[:start]
    state["next"] = ""
    out, streak, pauses = [], 0, 0
    for done, (tier, _, handle, extra) in enumerate(todo):
        name = extra[0] if extra else handle
        for words in BRAND_SEARCHES:
            before = len(errors)
            for r in web(f'"{name}" {words}', days, errors):
                t = plain(f"{r.get('title', '')} {r.get('href', '')}")
                if wanted(r) and any(n in t for n in names(handle, extra)):
                    out.append(item(r, f"Favourite brands (preference {tier})"))
            streak = streak + 1 if len(errors) > before else 0
            if streak == 5:
                if pauses == MAX_PAUSES:
                    state["next"] = handle
                    errors.append(f"Brand search: {len(todo) - done} brands left, they go first next run")
                    note("web search", f"{len(todo) - done} brands not searched")
                    return out
                pauses, streak = pauses + 1, 0
                time.sleep(PAUSE_SECONDS)
    return out

def instagram(days, errors):
    """Recent hiring captions from brand accounts, through Meta's official Business Discovery API."""
    token, me = os.getenv("IG_TOKEN"), os.getenv("IG_USER_ID")
    if not token or not me:
        return []
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    out, failed = [], []
    for tier, brands in enumerate(BRANDS, 1):
        for handle in brands:
            fields = f"business_discovery.username({handle}){{media.limit(12){{caption,permalink,timestamp}}}}"
            url = f"https://graph.facebook.com/{me}?" + urllib.parse.urlencode({"fields": fields})
            try:
                req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    media = json.load(r)["business_discovery"].get("media", {}).get("data", [])
            except Exception:
                failed.append(handle)
                continue
            for m in media:
                caption = m.get("caption", "")
                posted = datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
                if posted >= since and re.search(HIRING, caption.lower()) and re.search(FASHION, caption.lower()):
                    out.append({"group": f"Instagram, preference {tier}", "url": m["permalink"],
                                "title": f"@{handle}: {' '.join(caption.split())[:100]}"})
    if failed:
        errors.append(f"Instagram could not read {len(failed)}: {', '.join(failed)}")
    return out

def new_brands(errors):
    """The studio search phrases, kept only where they lead to an actual hiring post."""
    out = []
    for q in BRAND_QUERIES:
        out += [item(r, "Posts and vacancy pages") for r in web(f"{q} hiring designer", 31, errors) if wanted(r)]
    return out

def find(jobs, days, discover=False, brands=True, general=True):
    """Items not sent before, and a list of problems."""
    errors, found = [], []
    if brands:
        found += instagram(days, errors) + brand_search(days, errors, jobs.setdefault("meta:brands", {}))
    if general:
        found += site_posts(days, errors)
    if discover:
        found += new_brands(errors)
    fresh = {}
    for p in found:
        key = "post:" + hashlib.sha1(p["url"].encode()).hexdigest()[:12]
        if key not in jobs and key not in fresh and not gone(p["url"]):
            fresh[key] = p
    return fresh, errors
