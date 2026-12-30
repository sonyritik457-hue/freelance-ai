import os, httpx
# Allowlisted plugins only. To add one: a manifest entry plus a function; no dynamic code loading.
def telegram_test():
    r = httpx.get(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/getMe", timeout=15)
    return r.status_code == 200
def telegram_send(p):
    r = httpx.post(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/sendMessage",
                   json={"chat_id": p["chat_id"], "text": p["text"]}, timeout=20)
    if r.status_code != 200:
        raise RuntimeError(f"Telegram HTTP {r.status_code}")
    return "sent"
def github_test():
    r = httpx.get("https://api.github.com/user", timeout=15,
                  headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]})
    return r.status_code == 200
PLUGINS = {
 "telegram": {"name": "Telegram", "env": "TELEGRAM_BOT_TOKEN", "test": telegram_test, "send": telegram_send},
 "github": {"name": "GitHub (connection check)", "env": "GITHUB_TOKEN", "test": github_test}}
