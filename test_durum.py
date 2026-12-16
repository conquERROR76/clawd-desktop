# Writes fake state files for 5 conversations so Clawd can be tested
# without real sessions.
#   python test_durum.py [DIR]           5 sessions, fixed categories
#   python test_durum.py [DIR] --canli   keep cycling through all states
import os, sys, json, time, itertools

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("--")]
DIR = args[0] if args else os.path.join(HERE, "durum_test")
os.makedirs(DIR, exist_ok=True)

SESSIONS = [
    ("test-1-fikret", "C:/Users/Kaan/Desktop/claudelocal/FIKRET", "Araba videosu revize", "video", "mcp__filmcraft__command_run"),
    ("test-2-site", "C:/Users/Kaan/Desktop/claudelocal/site", "Portfolyo sitesi menü", "kod", "Edit"),
    ("test-3-helios", "C:/Users/Kaan/Desktop/claudelocal", "Helios 44-2 ilanları", "arama", "WebSearch"),
    ("test-4-afis", "C:/Users/Kaan/Desktop/claudelocal/afis", "Kiraz brief afişi", "onay", "AskUserQuestion"),
    ("test-5-ses", "C:/Users/Kaan/Desktop/claudelocal/FIKRET_ses", "Drone müziği", "bosta", ""),
]
SESSIONS2 = [
    ("test-6-kurgu", "C:/Users/Kaan/Desktop/claudelocal/INJECTOR", "5. hafta notları", "okuma", "Read"),
    ("test-7-kapak", "C:/Users/Kaan/Desktop/claudelocal/afis", "Reels kapak görseli", "gorsel", "mcp__photocraft__command_run"),
    ("test-8-muzik", "C:/Users/Kaan/Desktop/claudelocal/FIKRET_ses", "Jazz altlık ses", "ses", "mcp__earshot__rank"),
    ("test-9-teslim", "C:/Users/Kaan/Desktop/claudelocal/FIKRET", "Final teslim", "telegram", "Bash"),
    ("test-10-uyku", "C:/Users/Kaan/Desktop/claudelocal", "Dünkü sorular", "bosta", ""),
]
if "--grup2" in sys.argv:
    SESSIONS = SESSIONS2
ALL = ["video", "kod", "arama", "okuma", "gorsel", "ses", "telegram", "hata", "onay", "bosta", "calisma"]


def write(sid, cwd, label, cat, tool, when=None):
    st = {"kategori": cat, "olay": "test", "arac": tool, "zaman": when or time.time(),
          "baslangic": time.time() - 600, "cwd": cwd, "etiket": label, "transcript": ""}
    with open(os.path.join(DIR, sid + ".json"), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)


for s in SESSIONS:
    write(*s)
if "--grup2" in sys.argv:          # last one has been idle 6 minutes: asleep
    write(*SESSIONS[-1], when=time.time() - 360)
print("5 sahte yazışma yazıldı:", DIR)

if "--canli" in sys.argv:
    cyc = itertools.cycle(ALL)
    while True:
        time.sleep(6)
        for s in SESSIONS:
            write(s[0], s[1], s[2], next(cyc), "")
