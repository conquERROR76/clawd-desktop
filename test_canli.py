# Live checks against the real app on screen:
#  1. click storm while Clawd is closed  -> exactly one copy starts
#  2. click storm while Clawd is running -> still one copy, it refreshes
#  3. chat, cat, stacking, "remove this Clawd" and refresh bringing it back
# Uses three fake idle sessions (canli-a/b/c) that leave at the end.
import os, sys, json, time, socket, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
BAT = os.path.join(os.path.expanduser("~"), "Desktop", "Clawd.exe")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 100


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


def status():
    return json.loads(send(b"status", read=True).decode("utf-8"))


def copies():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "@(Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
                          "Where-Object { $_.CommandLine -like '*clawd.py*' }).Count"],
                         capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def storm(n):
    ps = [subprocess.Popen([BAT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for _ in range(n)]
    for p in ps:
        p.wait()


def hook(sid, ev, **kw):
    d = {"session_id": sid, "hook_event_name": ev, "cwd": "C:\\Users\\Kaan\\Desktop\\claudelocal", **kw}
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "hook.py")], input=json.dumps(d).encode())


def ok(name, cond, extra=""):
    print(("OK  " if cond else "HATA"), name, extra)
    return cond


res = []
# ---- 1
try:
    send(b"quit")
except Exception:
    pass
time.sleep(1.5)
t = time.time(); storm(N); time.sleep(4)
res.append(ok(f"kapaliyken {N} tik", copies() == 1, f"calisan kopya={copies()}  ({time.time() - t:.1f} sn)"))
# ---- 2
time.sleep(3.5)
before = status()["yenileme"]
t = time.time(); storm(N); time.sleep(4)
after = status()["yenileme"]
res.append(ok(f"acikken {N} tik", copies() == 1 and after > before, f"calisan kopya={copies()}, yenilendi={after > before}"))
# ---- 3
for s in ("canli-a", "canli-b", "canli-c"):
    hook(s, "UserPromptSubmit", prompt=f"Canli test {s[-1]}")
    hook(s, "Stop")
time.sleep(4)
send(b"test sohbet canli-a canli-b"); send(b"test kedi canli-c"); time.sleep(1)
cl = {c["sid"]: c for c in status()["clawds"]}
res.append(ok("sohbet", cl["canli-a"]["sosyal"] == "chat" and cl["canli-b"]["sosyal"] == "chat"))
res.append(ok("kedi", cl["canli-c"]["sosyal"] == "kedi" and cl["canli-c"]["anim"] == "kedi"))
time.sleep(8)
send(b"test ust canli-a canli-b"); time.sleep(1.5)
cl = {c["sid"]: c for c in status()["clawds"]}
res.append(ok("ust uste + sasirma", cl["canli-a"]["ustunde"] == "canli-b" and cl["canli-a"]["anim"] == "saskin"
              and cl["canli-b"]["anim"] == "saskin", str({k: (cl[k]["anim"], cl[k]["x"], cl[k]["y"], cl[k]["ustunde"])
                                                          for k in ("canli-a", "canli-b")})))
send(b"test kaldir canli-c"); time.sleep(2)
st = status()
res.append(ok("bu Clawd'u kaldir", "canli-c" not in {c["sid"] for c in st["clawds"]} and "canli-c" in st["kaldirilan"]))
subprocess.run([BAT]); time.sleep(3)
st = status()
res.append(ok("Clawd.bat ile yenile -> geri geldi", "canli-c" in {c["sid"] for c in st["clawds"]} and not st["kaldirilan"],
              f"{len(st['clawds'])} Clawd"))
for s in ("canli-a", "canli-b", "canli-c"):
    hook(s, "SessionEnd")
print(f"{sum(res)}/{len(res)} dogru")
