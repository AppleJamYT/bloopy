import collections, json, os, re, time, urllib.request, urllib.error

problems = collections.Counter()  # (where, what) -> times, reported once at the end of a run
KINDS = [  # pattern, plain name, what to try
    (r"429|rate.?limit|too many|quota|resource.exhausted", "rate limit or quota reached", "fewer searches, or wait a day"),
    (r"406|recaptcha|captcha", "captcha shown", "that site is refusing bots today"),
    (r"402|insufficient.balance", "no balance left", "top up, or remove that key"),
    (r"401|api.?key|unauthorized", "key or token rejected", "replace the secret in GitHub"),
    (r"403|blocked|forbidden", "blocked", "the site refuses GitHub's servers"),
    (r"time limit|timed? ?out", "timed out", "usually passes by the next run"),
    (r"error sending request|connection|urlopen|unreachable|reset", "connection refused or dropped",
     "often the site blocking; fewer searches help"),
    (r"404|not found", "not found", "check the model name or address"),
]

def describe(error):
    text = str(error)
    for pattern, name, _ in KINDS:
        if re.search(pattern, text, re.I):
            return name
    return " ".join(re.sub(r"https?://\S+", "", text).split())[:80] or type(error).__name__

def note(where, error):
    problems[(where, describe(error))] += 1

def problem_summary(limit=6):
    """The most frequent problems of this run, as one short message. Empty if there were none."""
    if not problems:
        return ""
    hints = {name: hint for _, name, hint in KINDS}
    lines = ["Most common problems this run:"]
    for (where, what), times in problems.most_common(limit):
        hint = hints.get(what)
        if where in ("Gemini", "Groq", "DeepSeek") and "quota" in what:
            hint = "wait a day, or add another AI key"
        lines.append(f"{times}× {where}: {what}" + (f" → {hint}" if hint else ""))
    if len(problems) > limit:
        lines.append(f"+ {len(problems) - limit} rarer kinds (see the Actions log)")
    return "\n".join(lines)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

def post(url, data, headers=None):
    req = urllib.request.Request(url, json.dumps(data).encode(),
                                 {"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

# backups in the order tried, each used only if its key is set: Groq is free, DeepSeek is paid
BACKUPS = [
    ("Groq", "GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "GROQ_MODEL", "openai/gpt-oss-120b"),
    ("DeepSeek", "DEEPSEEK_API_KEY", "https://api.deepseek.com/chat/completions", "DEEPSEEK_MODEL", "deepseek-flash"),
]
exhausted = set()  # providers that are out of quota for the rest of this run

def ask_backup(name, key_env, url, model_env, default, prompt, as_json):
    body = {"model": os.getenv(model_env) or default, "messages": [{"role": "user", "content": prompt}]}
    if as_json:
        body["response_format"] = {"type": "json_object"}
    for attempt in range(4):
        try:
            r = post(url, body, {"Authorization": f"Bearer {os.environ[key_env]}", "User-Agent": "job-bot/1.0"})
            text = r["choices"][0]["message"]["content"]
            if not text:
                raise ValueError(f"{name} sent no answer")
            return text
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # a short wait is the per-minute limit; a long one means the day's quota is gone
                try:
                    wait = float(e.headers.get("retry-after") or 30)
                except (AttributeError, ValueError):
                    wait = 30
                if wait > 90 or attempt == 3:
                    exhausted.add(name)
                    raise
                time.sleep(wait + 1)
            elif e.code in (500, 502, 503, 504) and attempt < 3:
                time.sleep(30)
            else:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 3:
                raise
            time.sleep(30)

def ask(prompt, as_json=False):
    """Gemini first, then each backup that has a key."""
    failures = []
    if "Gemini" not in exhausted:
        try:
            return ask_gemini(prompt, as_json)
        except Exception as e:
            if getattr(e, "code", None) == 429:
                exhausted.add("Gemini")
            failures.append(f"Gemini: {e}")
            note("Gemini", e)
    for backup in BACKUPS:
        if not os.getenv(backup[1]) or backup[0] in exhausted:
            continue
        try:
            return ask_backup(*backup, prompt, as_json)
        except Exception as e:
            failures.append(f"{backup[0]}: {e}")
            note(backup[0], e)
    raise RuntimeError("; ".join(failures) or "every AI service is out of quota")

def ask_gemini(prompt, as_json=False):
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    if as_json:
        body["generationConfig"] = {"responseMimeType": "application/json"}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    for attempt in range(3):
        try:
            r = post(url, body, {"x-goog-api-key": os.environ["GEMINI_API_KEY"]})
            try:
                return r["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError, TypeError):
                raise ValueError(f"Gemini sent no answer: {json.dumps(r)[:200]}")
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
            time.sleep(30)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
            time.sleep(30)

def telegram(method, data):
    url = f"https://api.telegram.org/bot{os.environ['TELEGRAM_TOKEN']}/{method}"
    for attempt in range(5):
        try:
            return post(url, data)
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 4:
                raise
            # Telegram says how long to wait when messages are sent too fast
            time.sleep(json.load(e).get("parameters", {}).get("retry_after", 30) + 1)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 4:
                raise
            time.sleep(10)
