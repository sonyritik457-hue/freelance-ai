#!/bin/sh
cd "$(dirname "$0")"
if [ ! -f .env ]; then
  cp .env.example .env
  sed -i "s/^API_TOKEN=.*/API_TOKEN=$(python -c 'import secrets;print(secrets.token_hex(24))')/" .env
  echo ".env ban gaya. 'nano .env' se AI key daalein, phir dobara chalayein."; exit
fi
exec python -m uvicorn main:app --host 127.0.0.1 --port 8000
