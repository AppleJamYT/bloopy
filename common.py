import json, os, time, urllib.request, urllib.error

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

def post(url, data, headers=None):
    req = urllib.request.Request(url, json.dumps(data).encode(),
                                 {"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

gemini_exhausted = False

def ask_deepseek(prompt, as_json):
    body = {"model": os.getenv("DEEPSEEK_MODEL") or "deepseek-flash",
            "messages": [{"role": "user", "content": prompt}]}
    if as_json:
        body["response_format"] = {"type": "json_object"}
    for attempt in range(3):
        try:
            r = post("https://api.deepseek.com/chat/completions", body,
                     {"Authorization": f"Bearer {os.environ['DEEPSEEK_API_KEY']}"})
            text = r["choices"][0]["message"]["content"]
            if not text:
                raise ValueError("DeepSeek sent no answer")
            return text
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            # a bad key or empty balance will not fix itself
            if getattr(e, "code", None) in (400, 401, 402, 422) or attempt == 2:
                raise
            time.sleep(30)

def ask(prompt, as_json=False):
    """Gemini first. DeepSeek, if its key is set, when Gemini fails."""
    global gemini_exhausted
    backup = os.getenv("DEEPSEEK_API_KEY")
    if backup and gemini_exhausted:
        return ask_deepseek(prompt, as_json)
    try:
        return ask_gemini(prompt, as_json)
    except Exception as e:
        if not backup:
            raise
        if getattr(e, "code", None) == 429:
            gemini_exhausted = True
        print("Gemini failed, using DeepSeek:", e)
        return ask_deepseek(prompt, as_json)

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
