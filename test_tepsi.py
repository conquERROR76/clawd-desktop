# Live checks for the tray icon and the three ways Clawd shows (mod /
# desktop / both). Restarts Clawd itself through Desktop\Clawd.exe; at the
# end Clawd is running again as at a normal start (tray icon, nothing picked).
import os, sys, json, time, socket, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(os.path.expanduser("~"), "Desktop", "Clawd.exe")
VIEW = os.path.join(os.path.expanduser("~"), ".claude", "clawd_gorunum.json")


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


def running():
    try:
        send(b"ping")
        return True
    except Exception:
        return False


def wait(cond, secs=15):
    t = time.time()
    while time.time() - t < secs:
        try:
            if cond():
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def view_file():
    with open(VIEW, encoding="utf-8") as f:
        return json.load(f)


def hook(sid, event):
    d = {"session_id": sid, "hook_event_name": event, "cwd": "C:/x", "prompt": "Tepsi testi"}
    subprocess.run([sys.executable, "-I", os.path.join(HERE, "hook.py")], input=json.dumps(d).encode())


sys.stdout.reconfigure(encoding="utf-8")
res = []
def ok(name, cond, extra=""):
    print(("OK  " if cond else "HATA"), name, extra); res.append(bool(cond))


if running():
    send(b"quit"); wait(lambda: not running())
subprocess.Popen([EXE]); wait(running)
time.sleep(2)
hook("tepsi-test-1", "UserPromptSubmit")
time.sleep(1.5)
s = status()
ok("acilista tepsi simgesi var", s["tepsi"] is True)
ok("acilista secim yok, masaustu Clawd yok", s["gorunum"] is None and not s["clawds"], f"gorunum={s['gorunum']} clawd={len(s['clawds'])}")

send(b"gorunum masaustu")
ok("masaustu secilince Clawd'lar geldi", wait(lambda: len(status()["clawds"]) > 0, 8), f"{len(status()['clawds'])} Clawd")
ok("masaustu: mod kapali yazildi", view_file()["mod"] is False and view_file()["masaustu"] is True)

send(b"gorunum mod")
ok("mod secilince masaustu Clawd'lar gitti", wait(lambda: not status()["clawds"], 8))
ok("mod: dosyada mod acik", view_file()["mod"] is True and view_file()["masaustu"] is False)

send(b"test dokunma 3700"); time.sleep(2.5)
ok("yalnizca modda 1 saat kurali kapatmiyor (tepside kalir)", running())

send(b"gorunum ikisi")
ok("ikisi: Clawd'lar geri geldi", wait(lambda: len(status()["clawds"]) > 0, 8))
ok("ikisi: dosyada ikisi de acik", view_file()["mod"] is True and view_file()["masaustu"] is True)

subprocess.run([EXE]); time.sleep(3)
ok("Clawd.exe tekrar -> ayni kopya, secim korunur", running() and status()["gorunum"] == "ikisi")

send(b"gorunum bozuk"); time.sleep(1)
ok("gecersiz secim yok sayilir", status()["gorunum"] == "ikisi")

hook("tepsi-test-1", "SessionEnd")
send(b"quit")
ok("kapat -> uygulama kapandi", wait(lambda: not running(), 10))

subprocess.Popen([EXE]); wait(running); time.sleep(2)
s = status()
ok("yeniden acilis: yine soruyor (secim yok)", s["gorunum"] is None and s["tepsi"] is True)
ok("son secim dosyada duruyor (mod gorunur kalir)", view_file()["gorunum"] == "ikisi")
print(f"{sum(res)}/{len(res)} dogru")
