# Live checks for: sidebar dots on the Clawd, stacking on a seated (desk)
# Clawd, right-click games once / always (and remembered). Needs Clawd running.
import os, sys, json, time, socket, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))


def send(msg, read=False):
    c = socket.create_connection(("127.0.0.1", 47613), timeout=2)
    c.sendall(msg); data = b""
    while read:
        p = c.recv(65536)
        if not p:
            break
        data += p
    c.close()
    return data


def cl():
    d = json.loads(send(b"status", read=True).decode("utf-8"))
    return d, {c["sid"]: c for c in d["clawds"]}


def hook(sid, ev, **kw):
    d = {"session_id": sid, "hook_event_name": ev, "cwd": "C:/Users/Kaan/Desktop/claudelocal", **kw}
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "hook.py")], input=json.dumps(d).encode())


res = []
def ok(name, cond, extra=""):
    print(("OK  " if cond else "HATA"), name, extra); res.append(cond)


S = ["uy-masa", "uy-ust", "uy-oyun", "uy-nokta"]
for s in S:
    hook(s, "UserPromptSubmit", prompt=f"Canli test {s}")
    hook(s, "Stop")
hook("uy-masa", "PreToolUse", tool_name="mcp__filmcraft__command_run", tool_input={})
time.sleep(4.5)

# dots
send(b"test nokta uy-nokta mavi"); time.sleep(0.6)
d, c = cl(); ok("mavi nokta -> 'bitti' tabelasi", c["uy-nokta"]["nokta"] == "mavi" and c["uy-nokta"]["anim"] == "bitti")
send(b"test nokta uy-nokta sari"); time.sleep(0.6)
d, c = cl(); ok("sari nokta -> el sallama", c["uy-nokta"]["nokta"] == "sari" and c["uy-nokta"]["anim"] == "onay")
send(b"test nokta uy-nokta yok"); time.sleep(0.6)
d, c = cl(); ok("nokta yok -> normal", c["uy-nokta"]["nokta"] is None and c["uy-nokta"]["anim"] in ("bosta", "yuru"))

# stacking on a seated (desk) Clawd
send(b"test ust uy-ust uy-masa"); time.sleep(4.5)       # surprise is over, base back at its desk
d, c = cl()
S_ = d["scale"]
ok("masadaki Clawd'un kafasina binme", c["uy-ust"]["ustunde"] == "uy-masa" and c["uy-masa"]["anim"] == "video"
   and abs(c["uy-ust"]["y"] + 24 * S_ - c["uy-masa"]["kafa_y"]) <= 1,
   f"ust ayak={c['uy-ust']['y'] + 24 * S_} masa kafa={c['uy-masa']['kafa_y']}")

# games
send(b"test oyna uy-oyun kedi"); time.sleep(1)
d, c = cl(); ok("bir kez kedi sev", c["uy-oyun"]["sosyal"] == "kedi" and c["uy-oyun"]["oyun"] == "kedi")
time.sleep(10)
d, c = cl(); ok("bir kez bitti, normale dondu", c["uy-oyun"]["oyun"] is None and c["uy-oyun"]["anim"] != "kedi")
send(b"test mod uy-oyun kedi"); time.sleep(9)
d, c = cl(); ok("hep kedi sev (8 sn sonra hala)", c["uy-oyun"]["mod"] == "kedi" and c["uy-oyun"]["anim"] == "kedi")
modes = json.load(open(os.path.join(HERE, "modlar.json"), encoding="utf-8"))
ok("hep modu dosyaya kaydedildi", modes.get("uy-oyun") == "kedi")
send(b"test mod uy-oyun dans"); time.sleep(1)
d, c = cl(); ok("hep dans", c["uy-oyun"]["anim"] == "dans")
hook("uy-oyun", "PreToolUse", tool_name="Edit", tool_input={}); time.sleep(1.2)
d, c = cl(); ok("is gelince gercek durum gorunur", c["uy-oyun"]["anim"] == "kod" and c["uy-oyun"]["mod"] == "dans")
hook("uy-oyun", "Stop"); time.sleep(2.5)
d, c = cl(); ok("is bitince yine dans", c["uy-oyun"]["anim"] == "dans")
send(b"test mod uy-oyun serbest"); time.sleep(1)
seen = set()
for _ in range(40):
    time.sleep(1)
    seen.add(cl()[1]["uy-oyun"]["anim"])
ok("kafasina gore takilsin: farkli seyler yapti", len(seen) >= 3, str(sorted(seen)))
send(b"test mod uy-oyun yok")
for s in S:
    hook(s, "SessionEnd")
print(f"{sum(res)}/{len(res)} dogru")
