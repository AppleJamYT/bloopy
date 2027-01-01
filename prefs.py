"""What to look for, in order of preference. Edit this file to change the ranking."""
import re, unicodedata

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

TYPES = ["design_house", "established_brand", "startup", "other"]  # export_house is dropped
TYPE_NAMES = {"design_house": "Fashion/design house", "established_brand": "Established brand",
              "startup": "Startup", "other": "Other", "": "Not checked"}
EXPORT = r"\b(exports?|exporters?|overseas|impex|exim|buying (house|agency))\b"

# Instagram handle -> other spellings of the name. One dict per preference level.
BRANDS = [
    {"ofridatribe": ["ofrida"], "kharakapas": ["khara kapas"], "akaaro": [], "aikeyah": [],
     "alwara.co": ["alwara"], "iroiro.in": ["iroiro", "iro iro"], "lovebirds.studio": ["lovebirds"],
     "encl.studio": ["encl"], "kriu_now": ["kriu"], "cord.in": ["cord studio"], "chrousworld": ["chrous"],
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

def order(job):
    """Sort key: favourite brand, then kind of employer, then city, then rating."""
    t = job.get("type", "")
    return (brand_tier(job.get("company", "")) or 9,
            TYPES.index(t) if t in TYPES else len(TYPES),
            city_rank(f"{job.get('location', '')} {job.get('city', '')}"),
            -job.get("rating", 0))
