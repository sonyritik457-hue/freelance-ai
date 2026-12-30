import os, time, httpx
PROVIDERS = [("groq", "https://api.groq.com/openai/v1/chat/completions", "GROQ"),
             ("openrouter", "https://openrouter.ai/api/v1/chat/completions", "OPENROUTER")]
def configured():
    return [n for n, _, p in PROVIDERS if os.getenv(p + "_API_KEY") and os.getenv(p + "_MODEL")]
def ask(system, user):
    errors = []
    for name, url, p in PROVIDERS:
        if name not in configured():
            continue
        for attempt in range(3):
            try:
                r = httpx.post(url, timeout=60, headers={"Authorization": "Bearer " + os.environ[p + "_API_KEY"]},
                    json={"model": os.environ[p + "_MODEL"], "messages": [
                        {"role": "system", "content": system}, {"role": "user", "content": user}]})
                if r.status_code == 429 or r.status_code >= 500:
                    errors.append(f"{name}: HTTP {r.status_code}")
                    time.sleep(2 ** attempt)
                    continue
                r.raise_for_status()
                text = r.json()["choices"][0]["message"]["content"]
                if not text:
                    raise ValueError("empty reply")
                return text
            except httpx.TransportError:
                errors.append(f"{name}: network error")
                time.sleep(2 ** attempt)
            except (httpx.HTTPStatusError, KeyError, ValueError, IndexError) as e:
                code = getattr(getattr(e, "response", None), "status_code", "bad reply")
                errors.append(f"{name}: {code}")
                break
    raise RuntimeError("; ".join(errors) or "No AI provider configured in .env")
