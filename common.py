import json, os, time, urllib.request, urllib.error

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

def post(url, data, headers=None):
    req = urllib.request.Request(url, json.dumps(data).encode(),
                                 {"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)

def ask(prompt, as_json=False):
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
