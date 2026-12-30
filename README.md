# FREELANCE_AI v0.1

## 1. Backend (Termux)
    termux-setup-storage
    pkg install python unzip git
    mkdir -p ~/freelance_ai_v2 && cd ~/freelance_ai_v2
    unzip ~/storage/downloads/freelance_ai.zip
    pip install fastapi uvicorn httpx
    sh backend/start.sh      # first run creates .env
    nano backend/.env        # add GROQ_API_KEY or OPENROUTER_API_KEY
    sh backend/start.sh      # keep this running

If pydantic-core fails to build: `pkg install rust`, then retry.

## 2. APK (GitHub Actions)
Create an empty private repo on github.com, then:

    cd ~/freelance_ai_v2
    git init -b main && git add . && git commit -m v0.1
    git remote add origin https://github.com/USERNAME/REPO.git
    git push -u origin main

Git asks for a Personal Access Token (with repo and workflow access) as the password.
Open the repo's Actions tab > Build APK > download `freelance-ai-apk`, unzip, install `app-debug.apk`.

## 3. Connect
In the app open Setup, keep http://127.0.0.1:8000, paste API_TOKEN from backend/.env, Save.

## Limits of v0.1
- AI employees only write text; they do not browse, send or publish.
- Plugins: Telegram (send after approval) and GitHub (connection check only).
- Not yet built: other plugins, plugin store search, automation, notifications, proposals, invoices, leads, memory, onboarding, Android tests.
- The app token is stored in app-private storage, not Android Keystore.
- Backend is for this phone only. Do not expose it to the internet.
- Backup: stop the server, then copy backend/agency.db.
