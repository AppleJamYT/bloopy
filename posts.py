"""Finds hiring posts and vacancy pages, and checks favourite brands."""
import datetime, hashlib, json, os, re, time, urllib.parse, urllib.request
from prefs import BRANDS, BRAND_QUERIES, CITIES, EXPORT, JOB_QUERIES, names, plain

HIRING = r"hiring|vacanc|we.?re looking|looking for (a|an)\b|join (our|the) team|job opening|open position|apply|\bintern(ship)?\b|careers?\b"
FASHION = r"fashion|design|atelier|couture|apparel|garment|textile|womenswear|studio"
SITES = ["linkedin.com/posts", "facebook.com", "instagram.com", "shine.com", "foundit.in", "apna.co"]

def web(query, days, errors):
    from ddgs import DDGS
    try:
        limit = "d" if days <= 1 else "w" if days <= 7 else "m" if days <= 31 else "y"
        return DDGS().text(query, region="in-en", timelimit=limit, max_results=10)
    except Exception as e:
        if "no results" not in str(e).lower():
            errors.append(str(e)[:100])
        return []
    finally:
        time.sleep(3)

def item(r, group):
    return {"group": group, "url": r["href"], "title": " ".join(r.get("title", "").split())[:120]}

def wanted(r):
    t = f"{r.get('title', '')} {r.get('body', '')}".lower()
    return bool(re.search(HIRING, t) and re.search(FASHION, t) and not re.search(EXPORT, t))

def site_posts(days, errors):
    out = []
    queries = [f"site:{s} hiring fashion designer {city}" for s in SITES for city, _ in CITIES]
    queries += [f"site:{s} hiring assistant designer womenswear India" for s in SITES]
    for q in queries + JOB_QUERIES:
        out += [item(r, "Posts and vacancy pages") for r in web(q, days, errors) if wanted(r)]
    return out

def brand_search(days, errors):
    out = []
    for tier, brands in enumerate(BRANDS, 1):
        for handle, extra in brands.items():
            name = extra[0] if extra else handle
            for r in web(f'"{name}" hiring designer India', days, errors):
                t = plain(f"{r.get('title', '')} {r.get('body', '')} {r.get('href', '')}")
                if wanted(r) and any(n in t for n in names(handle, extra)):
                    out.append(item(r, f"Favourite brands (preference {tier})"))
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
    out = []
    for q in BRAND_QUERIES:
        out += [item(r, "Studios you might like") for r in web(q, 365, errors)]
    return out

def find(jobs, days, discover):
    """Items not sent before, and a list of problems."""
    errors = []
    found = instagram(days, errors) + brand_search(days, errors) + site_posts(days, errors)
    if discover:
        found += new_brands(errors)
    fresh = {}
    for p in found:
        key = "post:" + hashlib.sha1(p["url"].encode()).hexdigest()[:12]
        if key not in jobs:
            fresh.setdefault(key, p)
    return fresh, errors
