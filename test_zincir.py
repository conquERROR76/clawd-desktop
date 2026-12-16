# End-to-end check: feeds fake hook JSON through hook.py into the real
# durum folder and asks the running Clawd (--status) what it shows.
# Each case is its own fake session; at the end they all get SessionEnd.
import os, sys, json, time, subprocess, socket

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable
CASES = [
    ("video", {"hook_event_name": "PreToolUse", "tool_name": "mcp__filmcraft__command_run", "tool_input": {}}),
    ("video", {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "ffmpeg -i a.mp4 b.mp4"}}),
    ("kod", {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {}}),
    ("arama", {"hook_event_name": "PreToolUse", "tool_name": "mcp__claude-in-chrome__navigate", "tool_input": {}}),
    ("okuma", {"hook_event_name": "PreToolUse", "tool_name": "Grep", "tool_input": {}}),
    ("gorsel", {"hook_event_name": "PreToolUse", "tool_name": "mcp__higgsfield__generate_image", "tool_input": {}}),
    ("ses", {"hook_event_name": "PreToolUse", "tool_name": "mcp__earshot__measure", "tool_input": {}}),
    ("telegram", {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                  "tool_input": {"command": "python -I C:\\Users\\Kaan\\Desktop\\claudelocal\\telegram_bildirim\\gonder.py x.mp4"}}),
    ("hata", {"hook_event_name": "PostToolUseFailure", "tool_name": "Read", "tool_input": {}}),
    ("onay", {"hook_event_name": "Notification", "notification_type": "permission_prompt"}),
    ("onay", {"hook_event_name": "PreToolUse", "tool_name": "AskUserQuestion", "tool_input": {}}),
    ("bosta", {"hook_event_name": "Stop"}),
    ("dusun", {"hook_event_name": "UserPromptSubmit", "prompt": "yeni soru"}),
    ("plan", {"hook_event_name": "PreToolUse", "tool_name": "TodoWrite", "tool_input": {}}),
    ("plan", {"hook_event_name": "PreToolUse", "tool_name": "mcp__ccd_turn__update_plan", "tool_input": {}}),
    ("ajan", {"hook_event_name": "PreToolUse", "tool_name": "Agent", "tool_input": {}}),
    ("kurulum", {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "pip install requests"}}),
    ("3d", {"hook_event_name": "PreToolUse", "tool_name": "mcp__blender__execute_blender_code", "tool_input": {}}),
    ("sikistirma", {"hook_event_name": "PreCompact"}),
]


def hook(payload):
    r = subprocess.run([PY, "-I", os.path.join(HERE, "hook.py")], input=json.dumps(payload).encode(), capture_output=True)
    assert r.returncode == 0 and not r.stdout, (r.returncode, r.stdout, r.stderr)


def status():
    c = socket.create_connection(("127.0.0.1", 47613), timeout=2)
    c.sendall(b"status"); data = b""
    while True:
        p = c.recv(65536)
        if not p:
            break
        data += p
    return {x["sid"]: x for x in json.loads(data.decode("utf-8"))["clawds"]}


sids = []
for i, (want, ev) in enumerate(CASES):
    sid = f"zincir-{i:02d}-{want}"
    sids.append(sid)
    base = {"session_id": sid, "cwd": "C:\\Users\\Kaan\\Desktop\\claudelocal", "transcript_path": ""}
    hook({**base, "hook_event_name": "SessionStart"})
    hook({**base, "hook_event_name": "UserPromptSubmit", "prompt": f"Zincir testi {want} durumu kontrol"})
    time.sleep(0.6)
    hook({**base, **ev})

# idle long ago -> should be asleep
p = os.path.join(HERE, "durum", "zincir-99-uyku.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump({"kategori": "bosta", "olay": "Stop", "arac": "", "zaman": time.time() - 400, "baslangic": time.time() - 900,
               "cwd": "C:\\Users\\Kaan\\Desktop\\claudelocal", "etiket": "Zincir testi uyku", "transcript": ""}, f)
sids.append("zincir-99-uyku")
CASES.append(("uyku", {}))

# a reply that took 200 s -> Stop celebrates
p = os.path.join(HERE, "durum", "zincir-98-kutlama.json")
hook({"session_id": "zincir-98-kutlama", "hook_event_name": "UserPromptSubmit", "prompt": "Zincir testi kutlama", "cwd": "C:/x"})
time.sleep(0.5)
d = json.load(open(p, encoding="utf-8")); d["tur_baslangic"] -= 200; d["zaman"] -= 1
json.dump(d, open(p, "w", encoding="utf-8"))
hook({"session_id": "zincir-98-kutlama", "hook_event_name": "Stop", "cwd": "C:/x"})
sids.append("zincir-98-kutlama")
CASES.append(("kutlama", {}))

time.sleep(3.5)
st = status()
ok = 0
for sid, (want, _) in zip(sids, CASES):
    got = st.get(sid, {})
    good = got.get("kategori") == want
    ok += good
    print(("OK  " if good else "HATA"), f"{sid:24s} beklenen={want:9s} gorunen={got.get('kategori')}/{got.get('anim')}  etiket={got.get('etiket')}")
print(f"{ok}/{len(sids)} dogru")

for sid in sids:
    hook({"session_id": sid, "hook_event_name": "SessionEnd", "cwd": ""})
time.sleep(1.5)
st = status()
leaving = [s for s in sids if s in st and st[s]["kategori"] == "cikis"]
gone = [s for s in sids if s not in st]
print(f"SessionEnd: {len(leaving)} yuruyerek cikiyor, {len(gone)} cikmis bile")
time.sleep(14)
st = status()
print("14 sn sonra ekranda kalan test Clawd'i:", len([s for s in sids if s in st]))
