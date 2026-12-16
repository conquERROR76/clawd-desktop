# Live checks for: double click opens the conversation, Telegram alert after
# a dot (dry run: Clawd must be started with CLAWD_TG_DENE=1), report card,
# sweat, sounds present, idle auto-close after an hour, Clawd.exe single copy.
import os, sys, json, time, socket, subprocess, glob

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(os.path.expanduser("~"), "Desktop", "Clawd.exe")
ME = "f4c64b4f"          # this conversation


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
    d = json.loads(send(b"status", read=True).decode("utf-8"))
    return d, {c["sid"][:8]: c for c in d["clawds"]}


def running():
    try:
        send(b"ping")
        return True
    except Exception:
        return False


def copies():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "@(Get-CimInstance Win32_Process -Filter \"Name='pythonw.exe'\" | "
                          "Where-Object { $_.CommandLine -like '*clawd.py*' }).Count"], capture_output=True, text=True).stdout.strip()
    return int(out or 0)


sys.stdout.reconfigure(encoding="utf-8")
res = []
def ok(name, cond, extra=""):
    print(("OK  " if cond else "HATA"), name, extra); res.append(bool(cond))


OTHER = "4dd51bab"       # another conversation: open it, then come back here
d, c = status()
f = glob.glob(os.path.expandvars(rf"%LOCALAPPDATA%\Claude-Data\*\claude-code-sessions\*\*\{c[OTHER]['yerel']}.json"))[0]
before = json.load(open(f, encoding="utf-8"))["lastFocusedAt"]
send(f"test ac {OTHER}".encode()); time.sleep(4)
after = json.load(open(f, encoding="utf-8"))["lastFocusedAt"]
send(f"test ac {ME}".encode()); time.sleep(2)
ok("cift tik -> yazisma acildi", after > before, f"lastFocusedAt {before} -> {after}")

log = os.path.join(HERE, "tg.log")
n0 = len(open(log, encoding="utf-8").read().splitlines()) if os.path.exists(log) else 0
send(f"test uyar {ME}".encode()); time.sleep(4)
lines = open(log, encoding="utf-8").read().splitlines() if os.path.exists(log) else []
png = os.path.join(HERE, "uyari", ME + ".png")
ok("telegram uyarisi (deneme modu)", len(lines) > n0 and "dene" in lines[-1] and os.path.exists(png), lines[-1] if lines else "")

send(b"test karne"); time.sleep(3)
ok("karne", os.path.exists(os.path.join(HERE, "karne", f"karne_{time.strftime('%Y-%m-%d')}.png")))

send(b"test terle 2"); time.sleep(0.6)
ok("terleme", status()[0]["clawds"][0]["terleme"] == 2)
send(b"test terle 0")

ok("sesler", all(os.path.exists(os.path.join(HERE, "ses", f"{n}_v1.wav")) for n in ("dogum", "kaldir", "kapat", "bitti", "onay")))

send(b"test dokunma 3595")
t = time.time()
while running() and time.time() - t < 30:
    time.sleep(1)
ok("1 saat dokunulmayinca kendini kapatti", not running(), f"{time.time() - t:.0f} sn sonra")

ps = [subprocess.Popen([EXE]) for _ in range(30)]
for p in ps:
    p.wait()
time.sleep(6)
ok("Clawd.exe 30 kez -> tek kopya", copies() == 1 and running(), f"kopya={copies()}")
print(f"{sum(res)}/{len(res)} dogru")
