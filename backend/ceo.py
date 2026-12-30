import json, uuid, threading
import ai, db
AGENTS = {
 "research": "market and competitor research", "opportunity": "ranking freelance niches",
 "gig": "gig titles, packages, FAQs", "seo": "keywords and listing optimisation",
 "proposal": "client proposals", "sales": "sales pipeline and follow-ups",
 "client": "client communication drafts", "writer": "content writing",
 "designer": "design briefs", "developer": "code drafts and technical plans",
 "qa": "quality review", "delivery": "delivery checklists",
 "finance": "pricing and finance advice", "analyst": "business analysis",
 "monitor": "risk and workflow checks"}
RULES = ("Reply in the owner's language. You only write text: you cannot browse, send or publish. "
         "Never invent experience, clients, earnings or demand numbers. Label assumptions.")
lock = threading.Lock()

def prompt(agent):
    return f"You are the {agent} employee of a freelancing agency. Job: {AGENTS[agent]}. {RULES}"

def plan(command):
    text = ai.ask("You are the AI CEO. Return ONLY a JSON array of 1 to 5 steps "
                  '[{"agent":"...","task":"..."}]. Agents: ' + ", ".join(AGENTS), command)
    try:
        steps = json.loads(text[text.index("["):text.rindex("]") + 1])
        good = [(s["agent"], str(s["task"])) for s in steps[:5] if s["agent"] in AGENTS]
    except (ValueError, KeyError, TypeError):
        good = []
    if not good:
        raise RuntimeError("CEO returned an invalid plan. Try again.")
    return good

def add(run_id, agent, text):
    return db.run("INSERT INTO tasks(run_id,agent,input,status) VALUES(?,?,?,'queued')", run_id, agent, text)

def execute(task_id, context=""):
    # atomic claim: a cancelled or stopped task never starts
    if db.stopped() or not db.run("UPDATE tasks SET status='running' WHERE id=? AND status='queued'", task_id):
        db.run("UPDATE tasks SET status='cancelled' WHERE id=? AND status='queued'", task_id)
        return None
    t = db.rows("SELECT * FROM tasks WHERE id=?", task_id)[0]
    try:
        out = ai.ask(prompt(t["agent"]), t["input"] + context)
        review = ai.ask("You are QA. Start with PASS or FAIL, then one line why. " + RULES,
                        f"Task: {t['input']}\n\nAnswer:\n{out}")
        ok = review.strip().upper().startswith("PASS")
        db.run("UPDATE tasks SET status=?,output=?,error=?,finished=CURRENT_TIMESTAMP WHERE id=?",
               "completed" if ok else "failed", out, "" if ok else review[:500], task_id)
        return out if ok else None
    except Exception as e:
        db.run("UPDATE tasks SET status='failed',error=?,finished=CURRENT_TIMESTAMP WHERE id=?", str(e)[:500], task_id)
        return None

def run_command(run_id, command):
    with lock:
        if db.stopped():
            return
        boss = db.run("INSERT INTO tasks(run_id,agent,input,status) VALUES(?,'ceo',?,'running')", run_id, command)
        try:
            steps = plan(command)
            ids = [(add(run_id, a, t), a) for a, t in steps]
            context, done = "", 0
            for tid, agent in ids:
                out = execute(tid, context)
                if out is None:
                    db.run("UPDATE tasks SET status='cancelled' WHERE run_id=? AND status='queued'", run_id)
                    break
                done += 1
                context += f"\n\nEarlier result from {agent}:\n{out[:3000]}"
            db.run("UPDATE tasks SET status=?,output=?,finished=CURRENT_TIMESTAMP WHERE id=?",
                   "completed" if done == len(ids) else "failed", f"{done}/{len(ids)} steps completed", boss)
        except Exception as e:
            db.run("UPDATE tasks SET status='failed',error=? WHERE id=?", str(e)[:500], boss)

def start(command):
    run_id = uuid.uuid4().hex[:8]
    threading.Thread(target=run_command, args=(run_id, command), daemon=True).start()
    return run_id
