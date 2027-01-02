"""What to look for, in order of preference. Edit this file to change the ranking."""
import datetime, re, unicodedata

# 1 = search the web for every brand daily. 3 = preference 1 daily, the others every third day
# (use this only if the daily report shows heavy blocking).
BRAND_ROTATION = 1

# (city, words that mean that city in a listing's location)
CITIES = [
    ("Delhi", r"delhi|\bncr\b|gurgaon|gurugram|noida|faridabad|ghaziabad|\bdl\b"),
    ("Jaipur", r"jaipur|rajasthan|\brj\b"),
    ("Mumbai", r"mumbai|thane|\bmh\b"),
    ("Bangalore", r"bangalore|bengaluru|karnataka|\bka\b"),
    ("Hyderabad", r"hyderabad|telangana|\btg\b|\bts\b"),
    ("Chennai", r"chennai|tamil nadu|\btn\b"),
]

MAX_AGE_DAYS = 45
CURRENT_PAY = 50000

TYPES = ["studio", "design_house", "established_brand", "startup", "other"]  # export_house is dropped
TYPE_NAMES = {"studio": "Studio / designer label", "design_house": "Design house",
              "established_brand": "Established brand", "startup": "Startup", "other": "Other",
              "recruiter": "Recruiter / consultancy / education", "": "Not checked"}
RECRUITER = r"consult|placement|recruit|staffing|manpower|job junction|naukripay|education|school|hr solutions"
TEXTILE = r"textile|print|\bcad\b|embroider"
ENTRY = r"assistant (?:\w+ )?designer|design assistant|junior|\bintern(ship)?\b"
SECTIONS = ["Fashion design", "Textile and print", "Recruiters and education"]
EXPORT = r"\b(exports?|exporters?|overseas|impex|exim|buying (house|agency))\b"

# Instagram handle -> other spellings of the name. One dict per preference level.
BRANDS = [
    {"ofridatribe": ["ofrida"], "kharakapas": ["khara kapas"], "akaaro": [], "aikeyah": [],
     "alwara.co": ["alwara"], "iroiro.in": ["iroiro", "iro iro"], "lovebirds.studio": ["lovebirds"],
     "encl.studio": ["encl studio"], "kriu_now": ["kriu"], "cord.in": ["cord studio"], "chrousworld": ["chrous"],
     "ode.to.odd": ["ode to odd"], "yavi": [], "injiri": [], "thepdfkstore": ["pdfk"],
     "gyaarah.baees": ["gyaarah baees"], "ekaco": ["eka co"], "novembernoon": ["november noon"]},
    {"bodicebodice": ["bodice"], "thesummerhouse.in": ["summerhouse", "the summer house"],
     "1111clothing": ["1111 clothing"], "ka_sha_india": ["ka sha"], "ura.maku": ["ura maku"],
     "ilovepero": ["pero"], "norblacknorwhite": ["norblack norwhite"], "makutextiles": ["maku textiles"],
     "kardo": [], "dressfolk": ["dress folk"], "khajoor.studio": ["khajoor"], "arokaofficial": ["aroka"],
     "doodlageofficial": ["doodlage"], "raw_mango": ["raw mango"]},
    {"p.e.l.l.a": ["pella"], "sensclo": [], "boito.in": ["boito"],
     "bouclebytaniageorge": ["boucle by tania george"], "grandmawouldapprove": ["grandma would approve"],
     "grassbygitikagoyal": ["grass by gitika goyal"], "houseofsoi": ["house of soi"],
     "sonofanoble": ["son of a noble"], "thejodilife": ["jodi life"], "tamarrind": []},
    {"dayandage.in": ["day and age", "dayandage"], "kokun.india": ["kokun"],
     "thelafaanistudio": ["lafaani"], "taarinianand": ["taarini anand"],
     "hannahkhiangteofficial": ["hannah khiangte"], "tigerandtwig": ["tiger and twig"],
     "jiwya": [], "acquire.acq": [], "snehaarora": ["sneha arora"]},
]

# roles and employers never to show
SKIP_ROLES = (r"\b(senior|sr|manager|machine|machinery|engineer\w*|technician|teacher|teaching|professor|"
              r"instructor|trainer|faculty|lecturer|lead|products?|interior|graphic|printer|models?|modell?ing)\b")
SKIP_COMPANIES = r"aditya birla"
# posts recruiting models often have no "model" in the headline
MODEL_CALL = (r"casting call|\bmodels? (required|wanted|needed)|"
              r"(hiring|looking for|need(ed)?) (a |an )?((female|male|fit|fashion) )*models?\b(?! (maker|making))")

# only clothing and textile design
NOT_CLOTHING = r"eye ?wear|spectacle|\bbags?\b|handbag|foot ?wear|\bshoes?\b|luggage|watch(es)?\b|accessor|furniture|toys?\b"
CLOTHING = r"apparel|garment|clothing|textile|womenswear|menswear|kids ?wear"
NOT_CLOTHING_COMPANY = r"eye ?wear|\bbags\b|handbag|foot ?wear|\bshoes\b|luggage"
UNPAID = r"(?<!not )(?<!not an )\bunpaid\b|\bno stipend|without (a |any )?stipend|stipend\s*[:\-]?\s*(nil|none)\b"

def blocked(title, company="", description=""):
    t, c = (re.sub(r"[-_/]+", " ", x.lower()) for x in (title, company))
    return bool(re.search(SKIP_ROLES, t)
                or re.search(SKIP_COMPANIES, f"{c} {t}")
                or (re.search(NOT_CLOTHING, t) and not re.search(CLOTHING, t))
                or re.search(NOT_CLOTHING_COMPANY, c)
                or re.search(UNPAID, f"{t} {description.lower()}"))

# searched every day for posts and vacancy pages
JOB_QUERIES = [
    '"Assistant Fashion Designer" womenswear India', '"Junior Fashion Designer" couture',
    '"Design Assistant" womenswear studio', '"Assistant Designer" designer label India',
    '"Fashion Design Intern" couture studio', '"Junior Designer" contemporary Indian wear',
    '"Assistant Designer" womenswear sampling', "independent fashion studio India hiring",
    "designer label studio assistant India", "womenswear designer studio internship",
    "fashion atelier assistant designer India", "emerging designer label careers India",
]
# searched weekly to find similar brands
BRAND_QUERIES = [
    "independent womenswear designer labels India", "contemporary couture studios India",
    "emerging womenswear designers India", "Indian luxury prêt-à-porter labels",
    "designer-led womenswear studios", "experimental womenswear brands India",
    "bespoke womenswear ateliers India", "Indian occasionwear design houses",
]

def plain(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return " " + re.sub(r"[^a-z0-9]+", " ", s).strip() + " "

def names(handle, extra):
    return [plain(n) for n in [handle, *extra]]

# words a company may add around its brand name
EXTRA = {"the", "studio", "studios", "india", "official", "clothing", "label", "designs", "design",
         "pvt", "private", "ltd", "limited", "llp"}

def core(s):
    words = plain(s).split()
    return "".join(w for w in words if w not in EXTRA) or "".join(words)

def brand_tier(company):
    """1-4 if the company name is a favourite brand, else None. "Kardo Logistics" is not "kardo"."""
    seen = {core(company), core(plain(company).split(" by ")[0])} - {""}
    for tier, brands in enumerate(BRANDS, 1):
        if any(core(n) in seen for h, extra in brands.items() for n in [h, *extra]):
            return tier
    return None

def city_rank(location):
    loc = location.lower()
    return next((i for i, (_, words) in enumerate(CITIES) if re.search(words, loc)), len(CITIES))

def posted_on(job):
    try:
        return datetime.date.fromisoformat(str(job.get("posted", ""))[:10])
    except ValueError:
        return None

def recent(job):
    """Within the cutoff. A job with no date is kept and sorts last in its group."""
    day = posted_on(job)
    return not day or (datetime.date.today() - day).days <= MAX_AGE_DAYS

def kind(job):
    t = job.get("type", "")
    if re.search(RECRUITER, job.get("company", "").lower()):
        return "recruiter"
    return "studio" if t in ("designer_label", "studio or atelier") else t

def section(job):
    if kind(job) == "recruiter":
        return 2
    return 1 if re.search(TEXTILE, job.get("title", "").lower()) else 0

def gap_years(job):
    try:
        return float(job.get("gap_years") or 0)
    except (TypeError, ValueError):
        return 0

def order(job):
    """Sort key: section, favourite brand, employer, entry level, experience gap, city, newest, rating."""
    t, day = kind(job), posted_on(job)
    return (section(job),
            brand_tier(job.get("company", "")) or 9,
            TYPES.index(t) if t in TYPES else len(TYPES),
            0 if re.search(ENTRY, job.get("title", "").lower()) else 1,
            1 if gap_years(job) >= 2 else 0,
            city_rank(f"{job.get('location', '')} {job.get('city', '')}"),
            -day.toordinal() if day else 0,
            -job.get("rating", 0))

def group_label(job):
    tier = brand_tier(job.get("company", ""))
    rank = city_rank(f"{job.get('location', '')} {job.get('city', '')}")
    return " · ".join(filter(None, [
        f"Favourite brand {tier}" if tier else "", TYPE_NAMES.get(kind(job), "Other"),
        CITIES[rank][0] if rank < len(CITIES) else "Other location"]))

def pay_note(job):
    pay = job.get("pay")
    if not pay:
        return "not stated"
    return "below current" if pay < CURRENT_PAY else "same as current" if pay == CURRENT_PAY else "above current"

LEGAL = {"pvt", "private", "ltd", "limited", "llp", "inc", "the", "india", "group", "co", "company"}

def same_job(a, b):
    """Same title and city, and one company name contained in the other."""
    words = [set(plain(x.get("company", "")).split()) - LEGAL for x in (a, b)]
    if not all(words) or plain(a.get("title", "")) != plain(b.get("title", "")):
        return False
    ranks = [city_rank(x.get("location", "")) for x in (a, b)]
    if ranks[0] != ranks[1] or (ranks[0] == len(CITIES) and plain(a.get("location", "")) != plain(b.get("location", ""))):
        return False
    return words[0] <= words[1] or words[1] <= words[0]
