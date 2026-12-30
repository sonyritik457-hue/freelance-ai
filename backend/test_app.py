import os, tempfile
os.environ["DB_PATH"] = tempfile.mktemp()
os.environ["API_TOKEN"] = "t" * 32
import main, ceo, ai, db
H = {"authorization": "Bearer " + "t" * 32}

def test_auth_money_stop_approval():
    try:
        main.auth("wrong"); raise AssertionError("auth passed")
    except main.HTTPException:
        pass
    main.add_money(main.Money(kind="income", rupees=100.5))
    assert main.dashboard()["profit"] == 100.5
    aid = main.draft(main.Message(chat_id="1", text="hi"))["approval_id"]
    assert main.decide(aid, "reject")["status"] == "rejected"
    main.system("emergency-stop")
    try:
        main.execute(main.Command(text="hello")); raise AssertionError("ran while stopped")
    except main.HTTPException:
        pass
    main.system("resume")

def test_ceo(monkeypatch):
    replies = iter(['[{"agent":"seo","task":"keywords"}]', "result", "PASS ok"])
    monkeypatch.setattr(ai, "ask", lambda *a: next(replies))
    ceo.run_command("r1", "do seo")
    assert [t["status"] for t in db.rows("SELECT status FROM tasks WHERE run_id='r1'")] == ["completed"] * 2
