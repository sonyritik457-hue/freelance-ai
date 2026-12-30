import os, json, secrets, pathlib
for line in pathlib.Path(".env").read_text().splitlines() if pathlib.Path(".env").exists() else []:
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())
from typing import Literal
from fastapi import FastAPI, Depends, Header, HTTPException
from pydantic import BaseModel, Field
import ai, ceo, db, plugins

db.init()
db.run("UPDATE tasks SET status='failed',error='Server restarted' WHERE status IN('running','queued')")
db.run("UPDATE approvals SET status='unknown',result='Server restarted; check manually' WHERE status='sending'")

def auth(authorization: str = Header("")):
    token = os.getenv("API_TOKEN", "")
    if len(token) < 16 or not secrets.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
        raise HTTPException(401, "Invalid token")

app = FastAPI(title="FREELANCE_AI", dependencies=[Depends(auth)])
API = "/api/v1"

class Command(BaseModel):
    text: str = Field(min_length=3, max_length=4000)
class Message(BaseModel):
    chat_id: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=4000)
class Client(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    note: str = ""
class Project(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    client_id: int | None = None
class Money(BaseModel):
    kind: Literal["income", "expense"]
    rupees: float = Field(gt=0, le=1e9)
    note: str = ""

def guard():
    if db.stopped():
        raise HTTPException(423, "Emergency Stop is ON")

@app.get(API + "/dashboard")
def dashboard():
    sums = {r["kind"]: r["s"] / 100 for r in db.rows("SELECT kind,SUM(paise) s FROM transactions GROUP BY kind")}
    count = lambda q: db.rows(q)[0]["n"]
    return {"stopped": db.stopped(), "providers": ai.configured(),
        "active_tasks": count("SELECT COUNT(*) n FROM tasks WHERE status IN('queued','running')"),
        "pending_approvals": count("SELECT COUNT(*) n FROM approvals WHERE status='pending'"),
        "clients": count("SELECT COUNT(*) n FROM clients"),
        "projects": count("SELECT COUNT(*) n FROM projects WHERE status='active'"),
        "income": sums.get("income", 0), "expense": sums.get("expense", 0),
        "profit": sums.get("income", 0) - sums.get("expense", 0)}

@app.get(API + "/agents")
def agents():
    return ceo.AGENTS

@app.post(API + "/ceo/execute")
def execute(c: Command):
    guard()
    return {"run_id": ceo.start(c.text)}

@app.get(API + "/tasks")
def tasks():
    return db.rows("SELECT * FROM tasks ORDER BY id DESC LIMIT 50")

@app.post(API + "/tasks/{tid}/cancel")
def cancel(tid: int):
    if not db.run("UPDATE tasks SET status='cancelled' WHERE id=? AND status='queued'", tid):
        raise HTTPException(409, "Only queued tasks can be cancelled")
    return {"ok": True}

@app.get(API + "/plugins")
def plugin_list():
    return [{"id": i, "name": p["name"], "configured": bool(os.getenv(p["env"]))} for i, p in plugins.PLUGINS.items()]

@app.post(API + "/plugins/{pid}/test")
def plugin_test(pid: str):
    p = plugins.PLUGINS.get(pid)
    if not p or not os.getenv(p["env"]):
        raise HTTPException(400, "Plugin not configured in .env")
    try:
        ok = p["test"]()
    except Exception:
        ok = False
    db.audit(f"plugin test {pid}: {ok}")
    return {"connected": ok}

@app.post(API + "/plugins/telegram/draft")
def draft(m: Message):
    guard()
    return {"approval_id": db.run("INSERT INTO approvals(plugin,payload) VALUES('telegram',?)", m.model_dump_json())}

@app.get(API + "/approvals")
def approvals():
    return db.rows("SELECT * FROM approvals ORDER BY id DESC LIMIT 50")

@app.post(API + "/approvals/{aid}/{action}")
def decide(aid: int, action: Literal["approve", "reject"]):
    if action == "approve":
        guard()
    new = "sending" if action == "approve" else "rejected"
    if not db.run("UPDATE approvals SET status=? WHERE id=? AND status='pending'", new, aid):
        raise HTTPException(409, "Already decided or missing")
    db.audit(f"approval {aid}: {action}")
    if action == "reject":
        return {"status": "rejected"}
    a = db.rows("SELECT * FROM approvals WHERE id=?", aid)[0]
    try:
        status, result = "sent", plugins.PLUGINS[a["plugin"]]["send"](json.loads(a["payload"]))
    except Exception as e:
        # never store the exception text of HTTP errors: it can contain the bot token
        status, result = "failed", str(e) if isinstance(e, RuntimeError) else type(e).__name__
    db.run("UPDATE approvals SET status=?,result=? WHERE id=?", status, result, aid)
    return {"status": status, "result": result}

@app.get(API + "/business")
def business():
    return {t: db.rows(f"SELECT * FROM {t} ORDER BY id DESC LIMIT 50") for t in ("clients", "projects", "transactions")}

@app.post(API + "/clients")
def add_client(c: Client):
    return {"id": db.run("INSERT INTO clients(name,note) VALUES(?,?)", c.name, c.note)}

@app.post(API + "/projects")
def add_project(p: Project):
    return {"id": db.run("INSERT INTO projects(name,client_id) VALUES(?,?)", p.name, p.client_id)}

@app.post(API + "/transactions")
def add_money(m: Money):
    return {"id": db.run("INSERT INTO transactions(kind,paise,note) VALUES(?,?,?)", m.kind, round(m.rupees * 100), m.note)}

@app.post(API + "/system/{action}")
def system(action: Literal["emergency-stop", "resume"]):
    on = action == "emergency-stop"
    db.run("INSERT OR REPLACE INTO settings VALUES('stop',?)", "1" if on else "0")
    if on:
        db.run("UPDATE tasks SET status='cancelled' WHERE status='queued'")
    db.audit(action)
    return {"stopped": on}
