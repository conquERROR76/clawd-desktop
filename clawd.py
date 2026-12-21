# Clawd desktop pets: one little orange crab per Claude Code conversation,
# walking on the top edge of the taskbar and acting out what the
# conversation is doing. Standard library only (tkinter + ctypes).
#
#   pythonw clawd.py --ac                start (tray icon, pick how Clawd shows); if already running, refresh it
#   pythonw clawd.py --ac --gorunum mod|masaustu|ikisi   start without asking
#   python  clawd.py --stop | --status   stop the running copy / print its state as JSON
#   python  clawd.py --sheet out.png     every animation as a PNG sheet (no window)
#   python  clawd.py --snapshot out.png --durum DIR [--demo sosyal]
#                                        real app logic, drawn off screen into a PNG
import os, sys, json, time, glob, math, random, socket, zlib, struct

FROZEN = getattr(sys, "frozen", False)          # running as the packaged Clawd.exe
RES = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))   # bundled read-only files
HERE = (os.environ.get("CLAWD_VERI") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Clawd")
        if FROZEN else os.path.dirname(os.path.abspath(__file__)))           # data: state, settings, logs
DURUM = os.path.join(HERE, "durum")
LOG = os.path.join(HERE, "clawd.log")
PORT = 47613                      # single-instance lock + toggle channel
W, H = 32, 24                     # sprite canvas in logical pixels
FPS = 10
KEY = "#ff00fe"                   # transparent colour key
POLL_TICKS = 5                    # read the state folder every 0.5 s
SLEEP_AFTER = 180                 # idle seconds before Clawd falls asleep
MAX_IDLE = 8 * 3600               # no update for this long: Clawd leaves
MIN_HOLD = 2.0                    # show an activity at least this long

# ---------------------------------------------------------------- palette
O = "#d97757"; K = "#1d1d1f"; WH = "#ffffff"
G1 = "#c9ced6"; G2 = "#8a9099"; G3 = "#4a4f57"; G4 = "#2c3036"
WOOD = "#a0673f"; WOODL = "#bf8152"; WOODD = "#6e4428"; SCR = "#1e2230"
C1 = "#5b9cf6"; C2 = "#3ccf8e"; C3 = "#f6c14b"; C4 = "#ef6f9a"; RED = "#ff4d4d"
PAPER = "#f6f1e4"; INK = "#b5ad9c"; GLASS = "#b9e3ff"
SMOKE1 = "#cfcfcf"; SMOKE2 = "#9a9a9a"; ZC = "#7f9cff"; NOTE = "#3a3a3a"
YEL = "#ffd23f"; SKY = "#8fd3ff"; GRASS = "#5cc96b"; SUN = "#ffcc33"
TG = "#2aa3e0"; PLANE = "#eef7ff"


class Grid:
    def __init__(self):
        self.p = [[None] * W for _ in range(H)]

    def r(self, x, y, w=1, h=1, c=O):
        for yy in range(y, y + h):
            if 0 <= yy < H:
                row = self.p[yy]
                for xx in range(x, x + w):
                    if 0 <= xx < W:
                        row[xx] = c

    def pat(self, x, y, rows, cmap):
        for j, line in enumerate(rows):
            for i, ch in enumerate(line):
                if ch in cmap:
                    self.r(x + i, y + j, 1, 1, cmap[ch])

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.r(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), 1, 1, c)

    def blob(self, cx, cy, rx, ry, c):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                if ((x - cx) / (rx + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2 <= 1:
                    self.r(x, y, 1, 1, c)

    def flipped(self):
        g = Grid()
        g.p = [list(reversed(row)) for row in self.p]
        return g


# ---------------------------------------------------------------- Clawd
# Arms are given for the left side, relative to the body's left edge;
# the right arm is the mirror image.
ARMS = {
    "mid": [(-2, 2, 2, 2)],
    "low": [(-2, 3, 2, 2)],
    "up": [(-2, -2, 2, 4)],
    "out": [(-4, -1, 2, 2), (-2, 1, 2, 2)],
    "reach": [(-4, 2, 4, 2)],
    "tapA": [(-1, 4, 2, 3)],
    "tapB": [(-1, 4, 2, 2)],
    "scratch1": [(-2, -1, 1, 4), (-1, -2, 3, 1)],
    "scratch2": [(-2, -1, 1, 4), (0, -2, 3, 1)],
    "none": [],
}
LEGS = {
    "stand": [(1, 2), (3, 2), (8, 2), (10, 2)],
    "walkA": [(1, 2), (3, 1), (8, 2), (10, 1)],
    "walkB": [(1, 1), (3, 2), (8, 1), (10, 2)],
    "short": [(1, 1), (3, 1), (8, 1), (10, 1)],
    "dangleA": [(2, 3), (4, 2), (7, 3), (9, 2)],
    "dangleB": [(2, 2), (4, 3), (7, 2), (9, 3)],
    "none": [],
}


def clawd(g, bx, by, legs="stand", eyes="open", la="mid", ra="mid", look=0, bw=12, bh=6):
    g.r(bx, by, bw, bh, O)
    for dx, h in LEGS[legs]:
        g.r(bx + dx, by + bh, 1, h, O)
    for dx, dy, w, h in ARMS[la]:
        g.r(bx + dx, by + dy, w, h, O)
    for dx, dy, w, h in ARMS[ra]:
        g.r(bx + bw - dx - w, by + dy, w, h, O)
    e1, e2 = bx + 3 + look, bx + bw - 4 + look
    if eyes == "open":
        g.r(e1, by + 1, 1, 2, K); g.r(e2, by + 1, 1, 2, K)
    elif eyes == "down":
        g.r(e1, by + 2, 1, 2, K); g.r(e2, by + 2, 1, 2, K)
    elif eyes == "blink":
        g.r(e1, by + 2, 1, 1, K); g.r(e2, by + 2, 1, 1, K)
    elif eyes == "closed":
        g.r(e1 - 1, by + 2, 2, 1, K); g.r(e2, by + 2, 2, 1, K)
    elif eyes == "happy":
        for e in (e1, e2):
            g.r(e - 1, by + 2, 1, 1, K); g.r(e, by + 1, 1, 1, K); g.r(e + 1, by + 2, 1, 1, K)
    elif eyes == "up":
        g.r(e1, by, 1, 2, K); g.r(e2, by, 1, 2, K)
    elif eyes == "wide":
        g.r(e1, by + 1, 1, 3, K); g.r(e2, by + 1, 1, 3, K)


STAND_Y = H - 8   # body top when standing on the ground


def desk(g):
    g.r(0, 17, 32, 2, WOOD); g.r(0, 17, 32, 1, WOODL)
    g.r(1, 19, 2, 5, WOODD); g.r(29, 19, 2, 5, WOODD)


GLYPH = {
    "<": ["..X", ".X.", "X..", ".X.", "..X"],
    ">": ["X..", ".X.", "..X", ".X.", "X.."],
    "/": ["..X", "..X", ".X.", "X..", "X.."],
    "note": [".XX", ".X.", ".X.", "XX.", "XX."],
    "z3": ["XXX", ".X.", "XXX"],
    "z4": ["XXXX", "..X.", ".X..", "XXXX"],
    "heart": [".X.X.", "XXXXX", ".XXX.", "..X.."],
}


def glyph(g, x, y, name, c):
    g.pat(x, y, GLYPH[name], {"X": c})


# ---------------------------------------------------------------- animations
def a_yuru():
    out = []
    for legs in ("walkA", "stand", "walkB", "stand"):
        g = Grid(); clawd(g, 10, STAND_Y, legs=legs, look=1); out.append(g)
    return out


def a_bosta():
    out = []
    for f in range(30):
        g = Grid()
        look = -1 if 10 <= f < 15 else (1 if 16 <= f < 21 else 0)
        eyes = "blink" if f in (26, 27) else "open"
        clawd(g, 10, STAND_Y, eyes=eyes, look=look, la="low", ra="low")
        out.append(g)
    return out


def a_uyku():
    out = []
    for f in range(30):
        g = Grid()
        breathe = 1 if f < 15 else 0      # body swells by one pixel
        clawd(g, 10 - breathe, 18, legs="none", eyes="closed", la="low", ra="low", bw=12 + 2 * breathe)
        for i in range(3):
            t = (f + i * 10) % 30
            y = 16 - t // 2
            x = 19 + t // 3
            glyph(g, x, y, "z3" if t < 14 else "z4", ZC)
        out.append(g)
    return out


def a_video():
    out = []
    for f in range(20):
        g = Grid()
        ra = "reach" if (f // 5) % 2 == 0 else "mid"
        clawd(g, 2, 11, legs="none", look=1, ra=ra, la="low")
        desk(g)
        g.r(16, 3, 15, 12, K); g.r(17, 4, 13, 10, SCR)
        g.r(22, 15, 3, 2, G3); g.r(20, 16, 7, 1, G3)
        # viewer with a little moving sun
        g.r(19, 5, 9, 3, SKY); g.r(19, 7, 9, 1, GRASS); g.r(19 + f % 8, 5, 1, 1, SUN)
        # three tracks scrolling under a fixed playhead
        tracks = [(9, 9, 6, (C1, C4)), (11, 7, 4, (C2, C3)), (13, 5, 4, (C2, C2))]
        for k, (ty, period, ln, cols) in enumerate(tracks):
            for x in range(17, 30):
                u = x - 17 + f + k * 3
                if u % period < ln:
                    g.r(x, ty, 1, 1, cols[(u // period) % 2])
        g.r(23, 8, 1, 6, RED)
        out.append(g)
    return out


def a_kod():
    out = []
    for f in range(8):
        g = Grid()
        a, b = ("tapA", "tapB") if f % 2 == 0 else ("tapB", "tapA")
        clawd(g, 10, 10, legs="none", eyes="down", la=a, ra=b)
        desk(g)
        g.r(7, 16, 18, 1, G3)
        for k in range(3):
            g.r(8 + ((f * 5 + k * 7) % 16), 16, 1, 1, G1)
        bob = (f // 4) % 2
        glyph(g, 10, 2 + bob, "<", C1); glyph(g, 14, 2 + bob, "/", C1); glyph(g, 18, 2 + bob, ">", C1)
        if f % 4 < 2:
            g.r(22, 6 + bob, 2, 1, C1)
        out.append(g)
    return out


LENS = [".GGGGG.", "GbbbbbG", "GwwbbbG", "GwbbbbG", "GbbbbbG", "GbbbbbG", ".GGGGG."]


def lens(g, lx, ly):
    g.pat(lx, ly, LENS, {"G": G3, "b": GLASS, "w": WH})


def a_arama():
    """Holds the magnifier up in its claw and looks around. Now and then it slips:
    it lands upright on the ground, Clawd peeks through it with one giant eye,
    then picks it up and carries on."""
    out = []
    for f in range(56):
        g = Grid()
        if f < 22 or f >= 46:                      # searching, magnifier in the raised claw
            k = f if f < 22 else f - 46
            sway = round(2 * math.sin(k * 2 * math.pi / 11))
            clawd(g, 5, STAND_Y, eyes="up", look=1, la="low", ra="out")
            hx, hy = 19, STAND_Y - 1                 # the raised claw
            lx, ly = 20 + sway, 5
            for d in (0, 1):
                g.line(hx + d, hy, lx + 2 + d, ly + 7, WOODD)
            lens(g, lx, ly)
        elif f < 26:                               # oops: it slips and falls
            clawd(g, 5, STAND_Y, eyes="wide", look=1, la="low", ra="mid")
            ly = [8, 12, 15, 16][f - 22]
            lens(g, 21, ly)
            g.r(23, ly + 7, 2, 23 - ly - 7, WOODD)
            if f >= 24:
                g.r(14, 9, 2, 4, YEL); g.r(14, 14, 2, 1, YEL)
        elif f < 38:                               # sneaks behind it: a huge eye through the glass
            bx = 5 + min(f - 26, 8)
            clawd(g, bx, STAND_Y, look=1, la="low", ra="low")
            g.pat(20, 16, LENS, {"G": G3, "b": GLASS, "w": WH})
            if f >= 30:                            # magnified: orange skin and a giant eye
                g.r(21, 17, 5, 5, O)
                blink = f in (34, 35)
                if blink:
                    g.r(22, 19, 3, 1, K)
                else:
                    g.r(22, 17, 3, 4, K); g.r(22, 17, 1, 1, WH)
                g.r(21, 17, 1, 1, WH)
            g.r(23, 23, 2, 1, WOODD)
        else:                                      # picks it up again
            k = f - 38
            clawd(g, 9, STAND_Y, eyes="happy" if k > 4 else "down", look=1, la="low", ra="reach")
            ly = 16 - k
            lens(g, 22, ly)
            g.line(21, STAND_Y + 2, 23, ly + 7, WOODD)
        out.append(g)
    return out


def a_calisma():
    """Working: typing at a little terminal, a gear turning over its head."""
    out = []
    lines = [7, 4, 9, 6, 3, 8, 5, 9, 4, 7]
    for f in range(16):
        g = Grid()
        clawd(g, 3, STAND_Y, look=1, la="low", ra="reach" if f % 2 else "mid")
        g.r(17, 5, 14, 11, K); g.r(18, 6, 12, 9, "#0d1a12")
        for r in range(4):
            n = lines[(r + f // 2) % len(lines)]
            g.r(19, 7 + r * 2, 1, 1, C2); g.r(21, 7 + r * 2, n, 1, "#2fa36b")
        if f % 4 < 2:
            g.r(19, 15 - 1, 2, 1, C2)
        g.r(23, 16, 2, 4, G3); g.r(20, 20, 8, 1, G3)
        cx, cy = 8, 8
        teeth = [(0, -3), (2, -2), (3, 0), (2, 2), (0, 3), (-2, 2), (-3, 0), (-2, -2)]
        for k, (dx, dy) in enumerate(teeth):
            if (k + f // 2) % 2 == 0:
                g.r(cx + dx, cy + dy, 1, 1, G2)
        g.blob(cx, cy, 2, 2, G1); g.r(cx, cy, 1, 1, G3)
        out.append(g)
    return out


def a_hatirla():
    """Remembering: looking up, chin in claw; the memory plays in a cloud window above."""
    out = []
    for f in range(20):
        g = Grid()
        clawd(g, 10, STAND_Y, eyes="up", look=1, la="scratch1" if (f // 5) % 2 else "scratch2", ra="low")
        k = f % 10
        if k >= 2:
            g.r(22, 14, 1, 1, WH)
        if k >= 4:
            g.r(24, 11, 2, 2, WH)
        if k >= 6:
            g.blob(28, 7, 2, 2, WH)
        out.append(g)
    return out


def a_okuma():
    out = []
    for f in range(40):
        g = Grid()
        clawd(g, 10, 12, legs="none", eyes="down", la="none", ra="none")
        g.r(8, 19, 17, 5, WOODD)
        g.r(9, 18, 7, 5, PAPER); g.r(17, 18, 7, 5, PAPER); g.r(16, 18, 1, 5, INK)
        for yy in (19, 21):
            g.r(10, yy, 5, 1, INK); g.r(18, yy, 5, 1, INK)
        if f in (30, 31):
            g.r(18, 15, 5, 3, PAPER)
        elif f in (32, 33):
            g.r(16, 13, 1, 5, PAPER)
        elif f in (34, 35):
            g.r(10, 15, 5, 3, PAPER)
        g.r(8, 19, 2, 2, O); g.r(22, 19, 2, 2, O)
        out.append(g)
    return out


def painting():
    px = {}
    for y in range(6, 14):
        for x in range(19, 29):
            px[(x, y)] = SKY if y < 10 else GRASS
    for x in range(19, 29):        # rolling hill edge
        top = 10 - (1 if 21 <= x <= 25 else 0)
        for y in range(top, 10):
            px[(x, y)] = GRASS
    for x, y in ((25, 7), (26, 7), (25, 8), (26, 8)):
        px[(x, y)] = SUN
    return sorted(px.items(), key=lambda kv: (kv[0][0], kv[0][1]))


def a_gorsel():
    out = []
    paint = painting()
    for f in range(24):
        g = Grid()
        g.line(24, 5, 19, 23, WOODD); g.line(24, 5, 29, 23, WOODD); g.line(24, 5, 24, 23, WOOD)
        g.r(18, 5, 12, 10, WOOD); g.r(19, 6, 10, 8, WH)
        n = int(len(paint) * (f + 1) / 24)
        for (x, y), c in paint[:n]:
            g.r(x, y, 1, 1, c)
        tip = paint[n - 1][0] if n else (20, 8)
        clawd(g, 3, STAND_Y, look=1, ra="mid", la="low")
        g.r(1, STAND_Y + 3, 3, 2, PAPER); g.r(1, STAND_Y + 3, 1, 1, C4); g.r(3, STAND_Y + 4, 1, 1, C1)
        g.line(17, STAND_Y + 2, tip[0] - 1, tip[1] + 1, WOODD)
        g.r(tip[0] - 1, tip[1], 1, 1, C4)
        out.append(g)
    return out


def a_ses():
    out = []
    for f in range(16):
        g = Grid()
        down = f % 4 >= 2
        by = STAND_Y + (1 if down else 0)
        clawd(g, 10, by, legs="short" if down else "stand", eyes="happy", la="low", ra="low")
        g.r(11, by - 2, 10, 1, G4); g.r(10, by - 1, 1, 2, G4); g.r(21, by - 1, 1, 2, G4)
        g.r(9, by + 1, 2, 3, G3); g.r(21, by + 1, 2, 3, G3)
        g.r(9, by + 2, 1, 1, C4); g.r(22, by + 2, 1, 1, C4)
        glyph(g, 4, 12 - (f % 16) // 2, "note", NOTE)
        glyph(g, 25, 14 - ((f + 8) % 16) // 2, "note", NOTE)
        out.append(g)
    return out


PLANE_PAT = ["W....", "WWW..", "tWWWW", ".tt.."]


def a_telegram():
    out = []
    for f in range(24):
        g = Grid()
        if f < 8:
            clawd(g, 4, STAND_Y, look=1, ra="out", la="low")
            g.pat(16, 11 - (f // 4), PLANE_PAT, {"W": PLANE, "t": TG})
        elif f < 10:
            clawd(g, 4, STAND_Y, look=1, ra="reach", la="low")
            g.pat(20, 14, PLANE_PAT, {"W": PLANE, "t": TG})
        else:
            s = (f - 10) / 13
            clawd(g, 4, STAND_Y, eyes="happy", ra="mid", la="low")
            x, y = round(20 + s * 12), round(14 - s * 13)
            for k in (1, 2, 3):
                tx, ty = round(20 + (s - k * .08) * 12), round(16 - (s - k * .08) * 13)
                if tx < x - 1:
                    g.r(tx, ty, 1, 1, G1)
            g.pat(x, y, PLANE_PAT, {"W": PLANE, "t": TG})
        out.append(g)
    return out


def a_hata():
    out = []
    for f in range(16):
        g = Grid()
        la = "scratch1" if (f // 2) % 2 == 0 else "scratch2"
        clawd(g, 10, STAND_Y, eyes="wide", la=la, ra="low")
        for i in range(3):
            t = (f + i * 5) % 15
            y = STAND_Y - 3 - t
            x = 14 + (i - 1) * 4 + (t // 5) % 2
            if t < 6:
                g.blob(x, y, 1, 1, SMOKE2)
            else:
                g.blob(x, y, 2, 1, SMOKE1)
        out.append(g)
    return out


def a_onay():
    out = []
    for f in range(8):
        g = Grid()
        ra = "up" if (f // 2) % 2 == 0 else "out"
        hop = 1 if f in (0, 1) else 0
        clawd(g, 10, STAND_Y - hop, legs="stand", eyes="open", la="low", ra=ra)
        if f % 4 < 3:
            g.r(5, 6, 2, 4, YEL); g.r(5, 11, 2, 2, YEL)
        out.append(g)
    return out


def a_pit():
    out = []
    g = Grid(); g.blob(16, 21, 1, 1, SMOKE1); out.append(g)
    g = Grid(); g.blob(16, 20, 3, 2, SMOKE1); g.blob(16, 20, 1, 1, WH); out.append(g)
    g = Grid(); g.blob(16, 19, 6, 4, SMOKE1); g.blob(15, 19, 3, 2, WH)
    for x, y in ((6, 13), (26, 12), (4, 21), (28, 20)):
        g.r(x, y, 1, 1, YEL)
    out.append(g)
    g = Grid(); clawd(g, 9, H - 5, legs="none", eyes="closed", bw=14, bh=5, la="none", ra="none")
    g.blob(5, 21, 2, 1, SMOKE1); g.blob(27, 21, 2, 1, SMOKE1); out.append(g)
    g = Grid(); clawd(g, 11, STAND_Y - 2, eyes="wide", bw=10, bh=8, la="up", ra="up"); out.append(g)
    for k in range(3):
        g = Grid(); clawd(g, 10, STAND_Y, eyes="happy" if k < 2 else "open")
        if k < 2:
            for x, y in ((6 - k, 13 - k), (25 + k, 12 - k), (5, 19), (27, 18)):
                g.r(x, y, 1, 1, YEL)
        out.append(g)
    return out


def a_tutul():
    out = []
    for f in range(4):
        g = Grid()
        clawd(g, 10, 10, legs="dangleA" if f < 2 else "dangleB", eyes="wide", la="up", ra="up")
        out.append(g)
    return out


def mini(g, x, y, f):
    """A tiny helper Clawd (5x4)."""
    g.r(x, y, 5, 3, O); g.r(x + 1, y + 1, 1, 1, K); g.r(x + 3, y + 1, 1, 1, K)
    if f % 2:
        g.r(x + 1, y + 3, 1, 1, O); g.r(x + 3, y + 3, 1, 1, O)
    else:
        g.r(x, y + 3, 1, 1, O); g.r(x + 4, y + 3, 1, 1, O)


def a_dusun():
    out = []
    for f in range(24):
        g = Grid()
        clawd(g, 6, STAND_Y, eyes="up", look=1, la="low", ra="mid")
        k = f % 12
        if k >= 2:
            g.r(19, 14, 1, 1, WH)
        if k >= 4:
            g.r(21, 11, 2, 2, WH)
        g.blob(26, 6, 4, 3, WH)
        if f < 12:
            for i in range(3):
                if k >= 5 + i * 2:
                    g.r(24 + i * 2, 6, 1, 1, G3)
        else:                      # idea!
            on = f % 4 < 2
            g.r(25, 4, 3, 3, YEL if on else C3); g.r(26, 7, 1, 1, G2)
            if on:
                g.r(24, 3, 1, 1, YEL); g.r(28, 3, 1, 1, YEL)
        out.append(g)
    return out


def a_plan():
    out = []
    rows = (11, 14, 17)
    for f in range(24):
        g = Grid()
        clawd(g, 3, STAND_Y, look=1, la="low", ra="reach")
        g.r(18, 8, 10, 14, WOODD); g.r(19, 10, 8, 11, PAPER); g.r(21, 7, 4, 2, G2)
        n = f // 6
        for i, y in enumerate(rows):
            g.r(20, y, 2, 2, G3); g.r(23, y, 3, 1, INK)
            if i < n:
                g.r(20, y, 2, 2, C2)
        ty = rows[min(n, 2)]
        g.line(18, STAND_Y + 2, 21, ty + 1, WOODD); g.r(21, ty + 1, 1, 1, K)
        out.append(g)
    return out


def a_ajan():
    out = []
    for f in range(16):
        g = Grid()
        clawd(g, 10, STAND_Y, legs="stand", la="up" if f % 8 < 4 else "out", ra="out" if f % 8 < 4 else "up")
        mini(g, 3 - f // 3, 20, f)
        mini(g, 24 + f // 3, 20, f + 1)
        if f % 8 < 4:
            g.r(15, 9, 2, 4, YEL); g.r(15, 14, 2, 1, YEL)
        out.append(g)
    return out


BOX, BOXD, TAPE = "#c8955a", "#9c6c3a", "#e7c08a"


def a_kurulum():
    out = []
    for f in range(24):
        g = Grid()
        clawd(g, 2, STAND_Y, look=1, la="low", ra="mid")
        g.r(19, 16, 10, 8, BOX); g.r(19, 16, 10, 1, TAPE); g.r(27, 17, 2, 7, BOXD)
        ay = 2 + (f % 8) * 2
        if ay < 14:
            g.r(23, ay, 2, 3, C2); g.r(21, ay + 3, 6, 1, C2); g.r(22, ay + 4, 4, 1, C2); g.r(23, ay + 5, 2, 1, C2)
        g.r(3, 12, 11, 2, G3); g.r(3, 12, 1 + (f * 10) // 23, 2, C2)
        out.append(g)
    return out


def a_3d():
    out = []
    pts = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    edges = [(a, b) for a in range(8) for b in range(a + 1, 8) if sum(p != q for p, q in zip(pts[a], pts[b])) == 1]
    for f in range(16):
        g = Grid()
        a, t = f * 2 * math.pi / 16, 0.5
        proj = []
        for x, y, z in pts:
            x, z = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
            y, z = y * math.cos(t) - z * math.sin(t), y * math.sin(t) + z * math.cos(t)
            proj.append((round(23 + x * 5), round(10 + y * 5), z))
        for i, j in edges:
            g.line(proj[i][0], proj[i][1], proj[j][0], proj[j][1], C1)
        for x, y, z in proj:
            if z > 0.3:
                g.r(x, y, 1, 1, WH)
        clawd(g, 2, STAND_Y, look=1, la="low", ra="out" if f % 8 < 4 else "reach")
        out.append(g)
    return out


def a_sikistirma():
    out = []
    for f in range(20):
        g = Grid()
        h = 8 - (f * 6) // 20
        for k in range(h):
            g.r(9, 23 - k, 14, 1, PAPER if k % 2 == 0 else INK)
        hop = 1 if f % 5 == 0 else 0
        clawd(g, 10, 23 - h - 8 - hop + 1, eyes="closed", la="up", ra="up")
        if f % 5 in (1, 2):
            g.r(6, 23 - h // 2, 2, 1, G2); g.r(24, 23 - h // 2, 2, 1, G2)
        out.append(g)
    return out


CONFETTI = [C1, C2, C3, C4, YEL]


def a_kutlama():
    out = []
    hops = [0, 1, 2, 3, 2, 1, 0, 0]
    for f in range(16):
        g = Grid()
        for i in range(12):
            g.r((i * 7 + 3) % 32, (i * 5 + f * 2) % 22, 1, 1, CONFETTI[i % 5])
        hop = hops[f % 8]
        clawd(g, 10, STAND_Y - hop, legs="short" if hop else "stand", eyes="happy", la="up", ra="up")
        out.append(g)
    return out


def a_saskin():
    out = []
    for f in range(10):
        g = Grid()
        hop = 2 if f < 2 else (1 if f < 3 else 0)
        arms = "up" if f < 4 else "mid"
        clawd(g, 10, STAND_Y - hop, legs="short" if hop else "stand", eyes="wide", la=arms, ra=arms)
        if f % 4 < 3:
            g.r(15, 5, 2, 5, YEL); g.r(15, 11, 2, 2, YEL)
        g.r(23, STAND_Y - hop - 1 + (f % 5) // 2, 1, 2, GLASS)
        out.append(g)
    return out


def a_sohbet():
    """Facing right. Frames 0-19: talking (bobbing), 20-39: listening and waving."""
    out = []
    for f in range(40):
        g = Grid()
        if f < 20:
            bob = 1 if f % 4 < 2 else 0
            # the words themselves appear in a small text balloon window
            clawd(g, 6, STAND_Y - bob, legs="stand", eyes="happy" if f % 8 < 4 else "open", look=1, la="low", ra="mid")
        else:
            nod = 1 if f % 6 < 3 else 0
            ra = "up" if (f // 3) % 2 == 0 else "out"
            clawd(g, 6, STAND_Y + nod, legs="short" if nod else "stand", look=1, la="low", ra=ra)
        out.append(g)
    return out


CAT, CATEYE = "#6d6f7a", "#d7f26b"
CAT_ROWS = ["X..X......", "XXXX......", "XeXe......", "XXXX......", ".XXXXXXX..", ".XXXXXXX..", ".XXXXXXX.."]


def cat(g, x, y, eyes_open=True, legs=0, tail=0, flip=False):
    rows = list(CAT_ROWS)
    rows.append([".X.X.X.X..", "..X.X.X.X.", ".XX....XX."][legs])
    tails = [[(8, 4), (9, 3), (9, 2)], [(8, 4), (9, 4), (9, 3)]][tail]
    pix = []
    for j, line in enumerate(rows):
        for i, ch in enumerate(line):
            if ch == "X":
                pix.append((i, j, CAT))
            elif ch == "e":
                pix.append((i, j, CATEYE if eyes_open else K))
    pix += [(i, j, CAT) for i, j in tails]
    for i, j, c in pix:
        g.r(x + (9 - i if flip else i), y + j, 1, 1, c)


def a_kedi():
    out = []
    for f in range(70):
        g = Grid()
        if f < 14:
            clawd(g, 3, STAND_Y, look=1, la="low", ra="mid", eyes="open" if f < 10 else "wide")
            cat(g, 31 - f, 16, legs=f % 2, tail=(f // 3) % 2)
        elif f < 56:
            clawd(g, 3, STAND_Y, eyes="happy", la="low", ra="none")
            pat = (f // 3) % 2
            g.r(15, STAND_Y + 1, 2, 2, O); g.r(16, STAND_Y - 1, 1, 2, O)
            g.r(17, 14 + pat, 4, 2, O)
            cat(g, 18, 16, eyes_open=False, legs=2, tail=(f // 4) % 2)
            hy = 12 - ((f - 14) % 14) // 2
            glyph(g, 23 + (f // 7) % 2, hy, "heart", C4)
        else:
            clawd(g, 3, STAND_Y, look=1, la="low", ra="up" if (f // 2) % 2 else "out", eyes="happy")
            cat(g, 18 + (f - 56), 16, legs=f % 2, tail=(f // 3) % 2, flip=True)
        out.append(g)
    return out


def a_pop():
    return list(reversed(a_pit()))


BLUE, AMBER = "#3b82f6", "#f5c400"


def a_bitti():
    """Finished, not read yet: holds up a blue sign with a tick."""
    out = []
    for f in range(16):
        g = Grid()
        hop = 1 if f % 8 in (0, 1) else 0
        clawd(g, 6, STAND_Y - hop, legs="short" if hop else "stand", eyes="happy" if f % 8 < 4 else "open",
              la="low", ra="up")
        g.r(19, 10 - hop, 1, 5, WOODD)
        g.r(14, 3 - hop, 11, 7, BLUE)
        for x, y in ((16, 6), (17, 7), (18, 8), (19, 7), (20, 6), (21, 5), (22, 4)):
            g.r(x, y - hop, 1, 1, WH)
        out.append(g)
    return out


def a_dans():
    out = []
    sway = [0, 1, 2, 1, 0, -1, -2, -1]
    arms = [("up", "out"), ("out", "up"), ("up", "up"), ("mid", "mid")]
    for f in range(16):
        g = Grid()
        la, ra = arms[(f // 2) % 4]
        clawd(g, 10 + sway[f % 8], STAND_Y - (1 if f % 4 == 0 else 0), legs="walkA" if f % 4 < 2 else "walkB",
              eyes="happy", la=la, ra=ra)
        glyph(g, 3 + (f // 4) % 2, 9 - (f % 8) // 2, "note", C4)
        glyph(g, 27 - (f // 4) % 2, 11 - ((f + 4) % 8) // 2, "note", C1)
        out.append(g)
    return out


def body_anchor(g):
    """Centre x and top row of Clawd's body (first orange run of 8+ pixels)."""
    for y, row in enumerate(g.p):
        run, start = 0, 0
        for x, c in enumerate(row + [None]):
            if c == O:
                if run == 0:
                    start = x
                run += 1
            else:
                if run >= 8:
                    return start + run / 2, y
                run = 0
    return 16, STAND_Y


ANIMS = {
    "yuru": a_yuru, "bosta": a_bosta, "uyku": a_uyku, "video": a_video, "kod": a_kod,
    "arama": a_arama, "okuma": a_okuma, "gorsel": a_gorsel, "ses": a_ses,
    "telegram": a_telegram, "hata": a_hata, "onay": a_onay, "pit": a_pit, "tutul": a_tutul,
    "dusun": a_dusun, "plan": a_plan, "ajan": a_ajan, "kurulum": a_kurulum, "3d": a_3d,
    "sikistirma": a_sikistirma, "kutlama": a_kutlama, "saskin": a_saskin, "sohbet": a_sohbet,
    "kedi": a_kedi, "pop": a_pop, "bitti": a_bitti, "dans": a_dans,
    "calisma": a_calisma, "hatirla": a_hatirla,
}
CAT_ANIM = {"cikis": "yuru", "bekliyor": "onay"}
WALKING = {"cikis"}
FLIPPABLE = {"yuru", "sohbet"}
CALM = {"uyku", "bosta", "okuma", "bitti"}       # drawn at 5 fps

TEXT = {
    "calisma": "Çalışıyor (komut çalıştırıyor)",
    "hatirla": "Eski bir yazışmayı / anıyı hatırlamaya çalışıyor",
    "dusun": "Düşünüyor",
    "video": "Video kurguluyor",
    "kod": "Kod yazıyor",
    "arama": "Webde araştırıyor",
    "okuma": "Dosya okuyor",
    "gorsel": "Görsel üzerinde çalışıyor",
    "ses": "Ses işi yapıyor",
    "telegram": "Telegram'a gönderiyor",
    "plan": "Plan / yapılacaklar listesi yazıyor",
    "ajan": "Yardımcı ajanlara iş dağıtıyor",
    "kurulum": "Bir şey indiriyor / kuruyor",
    "3d": "3D üzerinde çalışıyor",
    "sikistirma": "Hafızayı sıkıştırıyor",
    "kutlama": "Uzun bir işi bitirdi!",
    "hata": "Bir araç hata verdi, kafa kaşıyor",
    "onay": "Senden onay / cevap bekliyor!",
    "bosta": "Bitti, seni bekliyor",
    "bitti": "Bitti, sonucu henüz okumadın",
    "bekliyor": "Senden cevap bekliyor",
    "uyku": "Uyuyor",
    "cikis": "Yazışma kapandı, gidiyor",
}

# ---------------------------------------------------------------- PNG
def hex_rgb(c):
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def write_png(path, w, h, rows):
    """rows: list of bytes objects, RGB, 3*w each."""
    raw = b"".join(b"\x00" + r for r in rows)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


FONT = {
    "A": [".X.", "X.X", "XXX", "X.X", "X.X"], "B": ["XX.", "X.X", "XX.", "X.X", "XX."],
    "C": [".XX", "X..", "X..", "X..", ".XX"], "D": ["XX.", "X.X", "X.X", "X.X", "XX."],
    "E": ["XXX", "X..", "XX.", "X..", "XXX"], "G": [".XX", "X..", "X.X", "X.X", ".XX"],
    "H": ["X.X", "X.X", "XXX", "X.X", "X.X"], "I": ["XXX", ".X.", ".X.", ".X.", "XXX"],
    "K": ["X.X", "X.X", "XX.", "X.X", "X.X"], "L": ["X..", "X..", "X..", "X..", "XXX"],
    "M": ["X.X", "XXX", "XXX", "X.X", "X.X"], "N": ["XX.", "X.X", "X.X", "X.X", "X.X"],
    "O": [".X.", "X.X", "X.X", "X.X", ".X."], "P": ["XX.", "X.X", "XX.", "X..", "X.."],
    "R": ["XX.", "X.X", "XX.", "X.X", "X.X"], "S": [".XX", "X..", ".X.", "..X", "XX."],
    "T": ["XXX", ".X.", ".X.", ".X.", ".X."], "U": ["X.X", "X.X", "X.X", "X.X", "XXX"],
    "V": ["X.X", "X.X", "X.X", "X.X", ".X."], "Y": ["X.X", "X.X", ".X.", ".X.", ".X."],
    "Z": ["XXX", "..X", ".X.", "X..", "XXX"], "J": ["..X", "..X", "..X", "X.X", ".X."], " ": ["...", "...", "...", "...", "..."],
    "0": ["XXX", "X.X", "X.X", "X.X", "XXX"], "1": [".X.", "XX.", ".X.", ".X.", "XXX"],
    "2": ["XX.", "..X", ".X.", "X..", "XXX"], "3": ["XX.", "..X", ".X.", "..X", "XX."],
    "4": ["X.X", "X.X", "XXX", "..X", "..X"], "5": ["XXX", "X..", "XX.", "..X", "XX."],
    "6": [".XX", "X..", "XXX", "X.X", "XXX"], "7": ["XXX", "..X", ".X.", ".X.", ".X."],
    "8": ["XXX", "X.X", "XXX", "X.X", "XXX"], "9": ["XXX", "X.X", "XXX", "..X", "XX."],
    ".": ["...", "...", "...", "...", ".X."], "-": ["...", "...", "XXX", "...", "..."],
}

SHEET_ORDER = [  # label in the sheet, animation
    ("1 VIDEO", "video"), ("2 KOD", "kod"), ("3 ARAMA", "arama"), ("4 OKUMA", "okuma"),
    ("5 GORSEL", "gorsel"), ("6 SES", "ses"), ("7 TELEGRAM", "telegram"), ("8 HATA", "hata"),
    ("9 ONAY", "onay"), ("10 BOSTA", "bosta"), ("10 UYKU", "uyku"), ("11 CIKIS", "yuru"),
    ("PIT", "pit"), ("YURU", "yuru"), ("TUTUL", "tutul"),
    ("Y DUSUN", "dusun"), ("Y PLAN", "plan"), ("Y AJAN", "ajan"), ("Y KURULUM", "kurulum"),
    ("Y 3D", "3d"), ("Y SIKISTIR", "sikistirma"), ("Y KUTLAMA", "kutlama"),
    ("S SASKIN", "saskin"), ("S SOHBET", "sohbet"), ("S KEDI", "kedi"), ("S POP", "pop"),
    ("Y BITTI", "bitti"), ("M DANS", "dans"), ("Y CALISMA", "calisma"), ("Y HATIRLA", "hatirla"),
]


def make_sheet(path, cols=8, scale=4):
    bg, ground, txt = hex_rgb("#e8ecf1"), hex_rgb("#3b4252"), hex_rgb("#2e3440")
    lab_w, pad = 150, 6
    cw, ch = W * scale, H * scale
    width = lab_w + cols * (cw + pad)
    height = len(SHEET_ORDER) * (ch + pad + 4)
    img = [[bg] * width for _ in range(height)]
    for row, (name, anim) in enumerate(SHEET_ORDER):
        frames = ANIMS[anim]()
        if name.startswith("11"):
            frames = [f.flipped() for f in frames]      # leaving: walks off left
        picks = [frames[round(i * (len(frames) - 1) / max(1, cols - 1))] for i in range(cols)] if len(frames) >= cols else frames
        oy = row * (ch + pad + 4)
        # label
        for i, chh in enumerate(name):
            for j, line in enumerate(FONT.get(chh, FONT[" "])):
                for k, cc in enumerate(line):
                    if cc == "X":
                        for yy in range(3):
                            for xx in range(3):
                                img[oy + ch // 2 - 8 + j * 3 + yy][8 + i * 12 + k * 3 + xx] = txt
        for c, gr in enumerate(picks):
            ox = lab_w + c * (cw + pad)
            for y in range(H):
                for x in range(W):
                    col = gr.p[y][x]
                    if col:
                        rgb = hex_rgb(col)
                        for yy in range(scale):
                            r_ = img[oy + y * scale + yy]
                            for xx in range(scale):
                                r_[ox + x * scale + xx] = rgb
            for x in range(cw):
                for yy in range(2):
                    img[oy + ch + yy][ox + x] = ground
    write_png(path, width, height, [bytes(v for px in r for v in px) for r in img])


# ---------------------------------------------------------------- labels
def desktop_titles(cache):
    """cliSessionId -> info from the desktop app's local session files:
    title, archived, and the sidebar dot it would show (blue = finished
    after you last looked, yellow = it asked you something)."""
    base = os.environ.get("LOCALAPPDATA", "")
    out = cache.setdefault("map", {})
    mt = cache.setdefault("mtime", {})
    if "dirs" not in cache or time.time() - cache.get("dirs_at", 0) > 300:
        cache["dirs"] = glob.glob(os.path.join(base, "Claude-Data", "*", "claude-code-sessions", "*", "*"))
        cache["dirs_at"] = time.time()
    entries = []
    for d in cache["dirs"]:
        try:
            with os.scandir(d) as it:
                entries += [(e.path, e.stat().st_mtime) for e in it
                            if e.name.startswith("local_") and e.name.endswith(".json")]
        except Exception:
            pass
    for p, m in entries:
        try:
            if mt.get(p) == m:
                continue
            mt[p] = m
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            pts = d.get("postTurnSummary") or {}
            current = d.get("postTurnSummaryFor") == d.get("lastAssistantUuid")
            ask = ((d.get("turnWrapUp") or {}).get("needsUser") or
                   (pts.get("needs_action") if current and pts.get("status_category") == "blocked" else "") or "")
            info = {"title": d.get("title") or "", "archived": bool(d.get("isArchived")), "local": d.get("sessionId") or "",
                    "unread": (d.get("lastTurnEdgeAt") or 0) > (d.get("lastFocusedAt") or 0) + 1500,
                    "ask": str(ask)[:160]}
            for cid in [d.get("cliSessionId")] + list(d.get("priorCliSessionIds") or []):
                if cid:
                    out[cid] = info
        except Exception:
            pass
    return out


def desktop_groups(cache):
    """local session id -> sidebar group name (claude_desktop_config.json)."""
    base = os.environ.get("LOCALAPPDATA", "")
    out = cache.setdefault("map", {})
    for p in glob.glob(os.path.join(base, "Claude-Data", "*", "claude_desktop_config.json")):
        try:
            m = os.path.getmtime(p)
            if cache.get(p) == m:
                continue
            cache[p] = m
            with open(p, "r", encoding="utf-8") as f:
                prefs = json.load(f).get("preferences", {}).get("epitaxyPrefs", {})
            for scope in (prefs.get("dframe-group-scopes") or {}).values():
                names = {g.get("id"): g.get("name", "") for g in scope.get("groups", [])}
                for key, gid in (scope.get("assignments") or {}).items():
                    if gid in names:
                        out[key.split(":", 1)[-1]] = names[gid]
        except Exception:
            pass
    return out


def first_prompt(transcript):
    try:
        with open(transcript, "r", encoding="utf-8") as f:
            for i, line in enumerate(f):
                if i > 400:
                    break
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("type") != "user" or d.get("isMeta"):
                    continue
                c = (d.get("message") or {}).get("content")
                if isinstance(c, list):
                    c = " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
                if isinstance(c, str) and c.strip() and not c.lstrip().startswith("<"):
                    return " ".join(c.split()[:5])[:40]
    except Exception:
        pass
    return ""


def ago(sec):
    sec = int(sec)
    if sec < 60:
        return f"{sec} sn önce"
    if sec < 3600:
        return f"{sec // 60} dk önce"
    return f"{sec // 3600} sa önce"


# ---------------------------------------------------------------- extras
SES_DIR = os.path.join(HERE, "ses")
AYAR = os.path.join(HERE, "ayarlar.json")
AKSESUAR = os.path.join(HERE, "aksesuar.json")
GUNLUK_DIR = os.path.join(HERE, "gunluk")
KARNE_DIR = os.path.join(HERE, "karne")
UYARI_DIR = os.path.join(HERE, "uyari")
TG_SCRIPT = os.path.join(HERE, "tg.py")
USAGE = os.path.join(os.path.expanduser("~"), ".claude", "kullanim-paneli", "durum.json")
IDLE_QUIT = 3600          # no click / hover on any Clawd for an hour: Clawd closes itself
ALERT_AFTER = 600         # a blue / yellow dot older than this goes to Telegram (once)
KARNE_SAAT = (23, 30)     # the day's report card goes to Telegram at this time (if Clawd is running)


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except Exception:
        pass


# ---- sounds: tiny chiptune blips made here, no files to download
SOUNDS = {   # name: [(start Hz, end Hz, seconds, volume, wave)]
    "dogum": [(380, 880, 0.09, 0.32, "sine"), (1300, 1550, 0.06, 0.16, "sine")],
    "kaldir": [(760, 170, 0.17, 0.30, "sine"), (0, 0, 0.07, 0.07, "noise")],
    "kapat": [(784, 784, 0.09, 0.24, "sine"), (587, 587, 0.09, 0.24, "sine"), (392, 392, 0.18, 0.24, "sine")],
    "bitti": [(1047, 1047, 0.11, 0.24, "sine"), (1568, 1568, 0.22, 0.20, "sine")],
    "onay": [(880, 880, 0.07, 0.18, "square"), (0, 0, 0.05, 0.0, "sine"), (880, 880, 0.07, 0.18, "square")],
}
SOUND_VER = "v1"


def sound_path(name):
    return os.path.join(SES_DIR, f"{name}_{SOUND_VER}.wav")


def make_sounds():
    import wave
    os.makedirs(SES_DIR, exist_ok=True)
    sr = 22050
    for name, segs in SOUNDS.items():
        p = sound_path(name)
        if os.path.exists(p):
            continue
        out = bytearray()
        for f0, f1, dur, vol, kind in segs:
            n, ph = int(sr * dur), 0.0
            for i in range(n):
                t = i / n
                ph += 2 * math.pi * (f0 + (f1 - f0) * t) / sr
                env = min(1.0, i / (sr * 0.004)) * (1 - t) ** 1.5
                if kind == "noise":
                    v = random.uniform(-1, 1)
                elif kind == "square":
                    v = 0.6 if math.sin(ph) > 0 else -0.6
                else:
                    v = math.sin(ph)
                out += struct.pack("<h", int(max(-1.0, min(1.0, v * vol * env)) * 32767))
        with wave.open(p, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(out))


def play_sound(name, wait=False):
    try:
        import winsound
        flags = winsound.SND_FILENAME | winsound.SND_NODEFAULT | (0 if wait else winsound.SND_ASYNC)
        winsound.PlaySound(sound_path(name), flags)
    except Exception:
        pass


# ---- accessories by project / theme
def norm(s):
    s = str(s or "").replace("İ", "I").lower().replace("i̇", "i")
    return s.translate(str.maketrans("ışğüöç", "isguoc"))


DEFAULT_RULES = {
    "_aciklama": ("Clawd aksesuarları. 'anahtar' kelimeleri yazışma başlığında (proje: true ise sidebar grubu "
                  "ve klasör adında da) aranır, Türkçe harfler sadeleşir (ş->s, ı->i...). Her yuva (kafa, boyun, "
                  "yuz, el) için listede ilk eşleşen kazanır. Kafa: baret, tac, kep-mor, kep-kirmizi, bere, pervane. "
                  "Boyun: fular, papyon, kamera. Yüz: gozluk, gozluk-3d. El: injector. Gövde: takim-mor."),
    "_surum": 3,
    "kurallar": [
        {"ad": "Video / kurgu", "anahtar": ["video", "kurgu", "premiere", "davinci", "edit", "montaj"], "boyun": "fular"},
        {"ad": "Brief / yarışma (sadece başlıkta geçerse)", "anahtar": ["brief", "yarisma"], "kafa": "tac"},
        {"ad": "Drone", "anahtar": ["drone", "avata", "dji"], "kafa": "pervane"},
        {"ad": "Sosyal medya", "anahtar": ["instagram", "tiktok", "youtube", "reels"], "kafa": "kep-kirmizi"},
        {"ad": "Reklam / marka", "anahtar": ["reklam", "billboard", "marka", "brand", "logo"], "kafa": "bere"},
        {"ad": "Fotoğraf / kamera", "anahtar": ["foto", "lens", "kamera", "fuji", "focus"], "boyun": "kamera"},
        {"ad": "Etkinlik / sunum", "anahtar": ["sunum", "etkinlik", "event", "lansman"], "boyun": "papyon"},
        {"ad": "Kod / uygulama", "anahtar": ["kod", "uygulama", "site", "web", "qr", "app"], "yuz": "gozluk"},
        {"ad": "3D", "anahtar": ["3d", "blender"], "yuz": "gozluk-3d"},
    ],
}


def load_rules():
    if load_json(AKSESUAR, {}).get("_surum", 1) < DEFAULT_RULES["_surum"]:
        save_json(AKSESUAR, DEFAULT_RULES)      # newer defaults replace the old generated file
    return load_json(AKSESUAR, DEFAULT_RULES).get("kurallar", [])


def pick_accessories(rules, group, title, cwd):
    proj, ttl = norm(group) + " " + norm(os.path.basename(str(cwd or "").rstrip("\\/"))), norm(title)
    slots = {}
    for r in rules:
        text = ttl + (" " + proj if r.get("proje") else "")
        if any(norm(k) in text for k in r.get("anahtar", [])):
            for slot in ("kafa", "boyun", "yuz", "el", "govde"):
                if r.get(slot) and slot not in slots:
                    slots[slot] = r[slot]
    return tuple(sorted(slots.items()))


def body_box(g):
    """(left, right, top) of Clawd's body in a frame, or None."""
    for y, row in enumerate(g.p):
        run, start = 0, 0
        for x, c in enumerate(row + [None]):
            if c == O:
                if run == 0:
                    start = x
                run += 1
            else:
                if run >= 8:
                    return start, start + run - 1, y
                run = 0
    return None


HAND_ANIMS = {"yuru", "bosta", "dusun", "hatirla"}
NIGHT = (0, 6)            # 00:00-06:00: night cap, falls asleep sooner
SHARE_APPS = {"cpthost.exe": "Zoom ekran paylaşımı", "obs64.exe": "OBS", "obs32.exe": "OBS"}
INJ_ROWS = [".K.", "KKr", "GgG", "GgG", "RRR", "GgG", "KKK", ".S.", "r.r"]
INJ_COL = {"K": "#2a2d33", "r": "#d62828", "G": "#4b4f57", "g": "#7b808a", "R": "#d62828", "S": "#c9ced6"}
HAT_H = {"gece-takkesi": 5, "baret": 4, "tac": 3, "kep-mor": 2, "kep-kirmizi": 2, "bere": 3, "pervane": 4}


def draw_accessories(g, acc, i, flip, sweat, anim=""):
    box = body_box(g)
    if not box:
        return
    left, right, top = box
    bw = right - left + 1
    cx = left + bw // 2
    eyes = sorted({x for y in range(top, min(H, top + 4)) for x in range(left, right + 1) if g.p[y][x] == K})
    e1 = eyes[0] if eyes else left + 3
    e2 = next((x for x in eyes if x > cx - 1), right - 3)
    acc = dict(acc)
    hat = acc.get("kafa")
    if hat == "baret":
        # hard hat: tall round dome with a centre ridge, short brim, white shine
        Y, YD, YR = "#ffcc00", "#d4a000", "#e6b400"
        g.r(cx - 3, top - 4, 6, 1, Y)
        g.r(cx - 4, top - 3, 8, 1, Y)
        g.r(cx - 5, top - 2, 10, 1, Y)
        g.r(cx - 1, top - 4, 2, 3, YR)               # ridge
        g.r(left, top - 1, bw, 1, YD)               # brim
        g.r(cx - 3, top - 3, 1, 1, WH); g.r(cx - 4, top - 2, 1, 1, "#fff2a8")
    elif hat == "tac":
        g.pat(cx - 3, top - 3, ["X..X..X", "XXXXXXX", "XRXXXRX"], {"X": "#ffcf33", "R": RED})
    elif hat in ("kep-mor", "kep-kirmizi"):
        c, cd = ("#7c4dff", "#4b2db3") if hat == "kep-mor" else ("#e53935", "#a32522")
        g.r(cx - 4, top - 2, 8, 1, c); g.r(cx - 5, top - 1, 10, 1, c)
        g.r(cx - 8 if flip else cx + 5, top - 1, 3, 1, cd)
    elif hat == "bere":
        g.r(cx - 5, top - 2, 9, 1, "#2b2b2b"); g.r(cx - 6, top - 1, 11, 1, "#2b2b2b"); g.r(cx - 1, top - 3, 1, 1, "#2b2b2b")
    elif hat == "pervane":
        for k, c in enumerate((RED, YEL, C1, C2)):
            g.r(cx - 4 + k * 2, top - 1, 2, 1, c)
        g.r(cx - 3, top - 2, 6, 1, C1); g.r(cx, top - 3, 1, 1, G3)
        if i % 2:
            g.r(cx - 3, top - 4, 7, 1, G2)
        else:
            g.r(cx - 1, top - 4, 3, 1, G2)
    if acc.get("govde") == "takim-mor":
        # purple suit: jacket on the lower body and sleeves, white shirt V, dark tie
        PU, PUD = "#6d3fc6", "#4b2a8f"
        for y in range(top + 1, min(H, top + 6)):
            for x in range(max(0, left - 4), min(W, right + 5)):
                if g.p[y][x] == O and (y >= top + 3 or x < left or x > right):
                    g.p[y][x] = PU if (x < left or x > right) else (PUD if x in (left, right) else PU)
        g.r(cx - 1, top + 3, 2, 1, WH); g.r(cx - 2, top + 3, 1, 1, WH); g.r(cx + 1, top + 3, 1, 1, WH)
        g.r(cx - 1, top + 4, 2, 2, "#2a1a4a")
    if hat == "gece-takkesi":
        BL = "#3b5bdb"
        g.r(left, top - 1, bw, 1, WH)
        g.r(cx - 5, top - 2, 9, 1, BL); g.r(cx - 3, top - 3, 6, 1, WH); g.r(cx - 1, top - 4, 4, 1, BL)
        g.r(cx + 2, top - 5, 3, 1, BL); g.r(cx + 5, top - 5, 2, 2, WH)
    mood = acc.get("rozet")
    if mood == "bandaj":                       # rough day yesterday: a plaster on the head
        BAND, BAND2 = "#f2d3b3", "#d9a77f"
        for dx, dy in ((0, 0), (1, 1), (2, 2), (2, 0), (0, 2)):
            g.r(left + dx, top + 3 + dy, 1, 1, BAND)
        g.r(left + 1, top + 4, 1, 1, BAND2)
    elif mood == "madalya":                    # a clean, busy day yesterday: a medal
        g.r(right - 3, top + 3, 1, 1, RED); g.r(right - 2, top + 3, 1, 1, C1)
        g.r(right - 4, top + 4, 3, 2, "#ffcf33"); g.r(right - 3, top + 4, 1, 1, WH)
    neck = acc.get("boyun")
    if neck == "fular":
        g.r(left, top + 4, bw, 1, "#d62828"); g.r(left + 2, top + 4, 2, 2, "#9e1b1b")
        g.r(left + 2, top + 6, 1, 2, "#d62828"); g.r(left + 3, top + 6, 1, 1, "#d62828")
    elif neck == "papyon":
        g.pat(cx - 2, top + 3, ["XX.XX", "XXKXX", "XX.XX"], {"X": "#c62828", "K": K})
    elif neck == "kamera":
        g.r(left, top + 3, bw, 1, G4); g.r(cx - 2, top + 3, 5, 3, K); g.r(cx - 1, top + 4, 2, 1, G1); g.r(cx + 1, top + 3, 1, 1, RED)
    face = acc.get("yuz")
    if face == "gozluk":
        # small round glasses: dark rim, light lens with a shine, eye inside
        FR, LENS = "#2b2b2b", "#d6ecff"
        for ex in (e1, e2):
            g.r(ex - 1, top, 2, 1, FR); g.r(ex - 1, top + 3, 2, 1, FR)
            g.r(ex - 2, top + 1, 1, 2, FR); g.r(ex + 1, top + 1, 1, 2, FR)
            g.r(ex - 1, top + 1, 1, 2, LENS); g.r(ex - 1, top + 1, 1, 1, WH)
            g.r(ex, top + 1, 1, 2, K)
        if e2 - e1 > 4:
            g.r(e1 + 2, top + 1, e2 - e1 - 4, 1, FR)
    elif face == "gozluk-3d":
        for ex, c in ((e1, "#ff3b30"), (e2, "#2ec5ff")):
            g.r(ex - 1, top + 1, 3, 2, c); g.r(ex, top + 1, 1, 2, K); g.r(ex - 1, top, 3, 1, WH)
        if e2 - e1 > 3:
            g.r(e1 + 2, top, e2 - e1 - 3, 1, WH)
    if acc.get("el") == "injector" and anim in HAND_ANIMS:
        x0 = left - 5 if flip else right + 2
        g.pat(x0, top - 3, INJ_ROWS, INJ_COL)
    if sweat:
        g.r(right + 1, top - 1 + (i % 6) // 2, 1, 2, GLASS)
        if sweat > 1:
            g.r(left - 2, top + ((i + 3) % 6) // 2, 1, 2, GLASS)
            g.r(cx - 1, top - 3 - (i % 4) // 2, 1, 1, GLASS)


# ---- token usage (written by the usage panel mod)
def read_usage():
    d = load_json(USAGE, None)
    if not d:
        return None
    now = time.time()
    out = {"updated": 0, "limits": {}}
    try:
        out["updated"] = parse_iso(d.get("updatedAt"))
    except Exception:
        pass
    for lim in d.get("limits", []):
        try:
            reset = parse_iso(lim.get("resetsAt"))
        except Exception:
            reset = 0
        pct = float(lim.get("percent") or 0)
        if reset and now > reset:          # window already reset since the panel last wrote
            pct = 0.0
        out["limits"][lim.get("kind")] = {"pct": pct, "reset": reset}
    return out


def parse_iso(s):
    from datetime import datetime
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()


def sweat_level(usage):
    if not usage:
        return 0
    five = usage["limits"].get("five_hour", {}).get("pct", 0)
    week = usage["limits"].get("seven_day", {}).get("pct", 0)
    if five >= 90 or week >= 90:
        return 2
    if five >= 75 or week >= 80:
        return 1
    return 0


def until_text(ts):
    s = int(ts - time.time())
    if s <= 0:
        return "sıfırlandı"
    d, h, m = s // 86400, (s % 86400) // 3600, (s % 3600) // 60
    if d:
        return f"{d} gün {h} sa sonra sıfırlanır"
    if h:
        return f"{h} sa {m} dk sonra sıfırlanır"
    return f"{m} dk sonra sıfırlanır"


def usage_color(p):
    return "#3ccf8e" if p < 60 else ("#f6c14b" if p < 85 else "#ef4444")


# ---- drawing into memory with GDI (screen capture is black here)
class Paper:
    """An in-memory RGB image with Windows-font text; saves as PNG."""

    def __init__(self, w, h, bg):
        import ctypes
        from ctypes import wintypes
        self.ct, self.wt = ctypes, wintypes
        u, gd = ctypes.windll.user32, ctypes.windll.gdi32
        vp = ctypes.c_void_p
        gd.CreateCompatibleDC.restype = vp; gd.CreateCompatibleDC.argtypes = [vp]
        gd.CreateFontW.restype = vp
        gd.CreateFontW.argtypes = [ctypes.c_int] * 5 + [ctypes.c_uint] * 8 + [ctypes.c_wchar_p]
        gd.SelectObject.restype = vp; gd.SelectObject.argtypes = [vp, vp]
        gd.CreateDIBSection.restype = vp
        gd.CreateDIBSection.argtypes = [vp, vp, ctypes.c_uint, ctypes.POINTER(vp), vp, ctypes.c_uint]
        gd.SetTextColor.argtypes = [vp, ctypes.c_uint]; gd.SetBkMode.argtypes = [vp, ctypes.c_int]
        gd.DeleteObject.argtypes = [vp]; gd.DeleteDC.argtypes = [vp]
        u.DrawTextW.argtypes = [vp, ctypes.c_wchar_p, ctypes.c_int, ctypes.POINTER(wintypes.RECT), ctypes.c_uint]
        self.u, self.gd = u, gd
        self.w, self.h = w, h

        class BIH(ctypes.Structure):
            _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                        ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                        ("biSizeImage", ctypes.c_uint32), ("a", ctypes.c_int32), ("b", ctypes.c_int32),
                        ("c", ctypes.c_uint32), ("d", ctypes.c_uint32)]
        self.dc = gd.CreateCompatibleDC(None)
        bits = vp()
        self.bmp = gd.CreateDIBSection(self.dc, ctypes.byref(BIH(40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)), 0,
                                       ctypes.byref(bits), None, 0)
        self.old = gd.SelectObject(self.dc, self.bmp)
        self.buf = (ctypes.c_uint8 * (w * h * 4)).from_address(bits.value)
        gd.SetBkMode(self.dc, 1)
        self.fonts = {}
        self.rect(0, 0, w, h, bg)

    def font(self, pt, bold):
        k = (pt, bold)
        if k not in self.fonts:
            self.fonts[k] = self.gd.CreateFontW(-round(pt * 96 / 72), 0, 0, 0, 700 if bold else 400, 0, 0, 0, 1, 0, 0, 5, 0,
                                                "Segoe UI")
        return self.fonts[k]

    def px(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 4
            self.buf[i], self.buf[i + 1], self.buf[i + 2] = col[2], col[1], col[0]

    def rect(self, x, y, w, h, col):
        r, g, b = hex_rgb(col) if isinstance(col, str) else col
        for yy in range(max(0, int(y)), min(self.h, int(y + h))):
            base = yy * self.w * 4
            for xx in range(max(0, int(x)), min(self.w, int(x + w))):
                i = base + xx * 4
                self.buf[i], self.buf[i + 1], self.buf[i + 2] = b, g, r

    def text(self, x, y, s, pt=10, bold=False, col="#2b2b2b", max_w=2000, measure=False):
        DT_WORDBREAK, DT_CALCRECT, DT_NOPREFIX = 0x10, 0x400, 0x800
        self.gd.SelectObject(self.dc, self.font(pt, bold))
        rc = self.wt.RECT(int(x), int(y), int(x + max_w), int(y))
        self.u.DrawTextW(self.dc, s, -1, self.ct.byref(rc), DT_WORDBREAK | DT_CALCRECT | DT_NOPREFIX)
        w, h = rc.right - rc.left, rc.bottom - rc.top
        if not measure:
            r, g, b = hex_rgb(col)
            self.gd.SetTextColor(self.dc, r | (g << 8) | (b << 16))
            self.u.DrawTextW(self.dc, s, -1, self.ct.byref(rc), DT_WORDBREAK | DT_NOPREFIX)
        return w, h

    def sprite(self, g, x, y, scale):
        for j, row in enumerate(g.p):
            for i, col in enumerate(row):
                if col:
                    self.rect(x + i * scale, y + j * scale, scale, scale, col)

    def disc(self, cx, cy, r, col, ring=None, ring_w=0):
        for yy in range(int(cy - r - 1), int(cy + r + 2)):
            for xx in range(int(cx - r - 1), int(cx + r + 2)):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if d <= (r - ring_w) ** 2:
                    self.px(xx, yy, hex_rgb(col))
                elif ring and d <= r * r:
                    self.px(xx, yy, hex_rgb(ring))

    def donut(self, cx, cy, r_out, r_in, pct, col, track="#e5e0d8"):
        for yy in range(int(cy - r_out - 1), int(cy + r_out + 2)):
            for xx in range(int(cx - r_out - 1), int(cx + r_out + 2)):
                d = math.hypot(xx - cx, yy - cy)
                if r_in <= d <= r_out:
                    ang = (math.degrees(math.atan2(xx - cx, -(yy - cy))) + 360) % 360
                    self.px(xx, yy, hex_rgb(col if ang <= pct * 3.6 else track))

    def save(self, path):
        raw = bytes(self.buf)
        rows = [bytes(v for x in range(self.w) for v in (raw[(y * self.w + x) * 4 + 2], raw[(y * self.w + x) * 4 + 1],
                                                          raw[(y * self.w + x) * 4])) for y in range(self.h)]
        write_png(path, self.w, self.h, rows)

    def close(self):
        self.gd.SelectObject(self.dc, self.old); self.gd.DeleteObject(self.bmp)
        for f in self.fonts.values():
            self.gd.DeleteObject(f)
        self.gd.DeleteDC(self.dc)


def clawd_card(g, title, line, out, flag=None):
    """Photo for the Telegram alert: the Clawd big, the conversation and the reason."""
    p = Paper(520, 330, "#fff8ec")
    p.rect(0, 0, 520, 4, O)
    p.rect(132, 18, 256, 192, "#56708f"); p.rect(132, 196, 256, 14, "#1f2430")
    p.sprite(g, 132, 10, 8)
    if flag:
        p.disc(132 + 32, 10 + 32, 20, BLUE if flag == "mavi" else AMBER, ring=WH, ring_w=4)
    _, h1 = p.text(24, 226, title, 13, True, "#2b2b2b", 472)
    p.text(24, 230 + h1, line, 10, False, "#b4532f", 472)
    p.save(out); p.close()


# ---- end-of-day report card
KARNE_RENK = {
    "video": "#ef6f9a", "kod": "#5b9cf6", "arama": "#8fd3ff", "okuma": "#b5ad9c", "gorsel": "#3ccf8e",
    "ses": "#f6c14b", "telegram": "#2aa3e0", "calisma": "#d97757", "dusun": "#e8a87c", "plan": "#a78bfa",
    "ajan": "#f97316", "kurulum": "#c8955a", "3d": "#22d3ee", "sikistirma": "#94a3b8", "hata": "#ff4d4d",
    "onay": "#ffd23f", "hatirla": "#c9a46a",
}
KARNE_AD = {
    "video": "video", "kod": "kod", "arama": "arama", "okuma": "okuma", "gorsel": "görsel", "ses": "ses",
    "telegram": "telegram", "calisma": "çalışma", "dusun": "düşünme", "plan": "plan", "ajan": "ajan",
    "kurulum": "kurulum", "3d": "3D", "sikistirma": "sıkıştırma", "hata": "hata", "onay": "seni bekledi", "hatirla": "hatırlama",
}


def karne_data(day):
    """Minutes per conversation and activity for one day, from gunluk/<day>.jsonl."""
    events = {}
    try:
        with open(os.path.join(GUNLUK_DIR, day + ".jsonl"), "r", encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                    events.setdefault(e["s"], []).append((e["t"], e["k"]))
                except Exception:
                    pass
    except Exception:
        return {}
    out = {}
    for sid, ev in events.items():
        ev.sort()
        mins = {}
        for (t, k), (t2, _) in zip(ev, ev[1:] + [(min(ev[-1][0] + 60, time.time()), None)]):
            if k in KARNE_RENK:
                mins[k] = mins.get(k, 0) + min(t2 - t, 600) / 60     # gaps over 10 min do not count
        if sum(mins.values()) >= 0.5:
            out[sid] = mins
    return out


def karne_data_dir(day, folder):
    """Like karne_data, plus '_hata_sayisi': how many tool errors that day."""
    global GUNLUK_DIR
    keep, GUNLUK_DIR = GUNLUK_DIR, folder
    try:
        data = karne_data(day)
    finally:
        GUNLUK_DIR = keep
    try:
        with open(os.path.join(folder, day + ".jsonl"), "r", encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except Exception:
                    continue
                if e.get("k") == "hata" and e.get("s") in data:
                    data[e["s"]]["_hata_sayisi"] = data[e["s"]].get("_hata_sayisi", 0) + 1
    except Exception:
        pass
    return data


def fmt_min(m):
    m = int(round(m))
    return f"{m // 60} sa {m % 60} dk" if m >= 60 else f"{m} dk"


def make_karne(day, out, titles, rules, groups):
    data = karne_data(day)
    rows = sorted(data.items(), key=lambda kv: -sum(v for k, v in kv[1].items() if k != "onay"))[:10]
    W_, row_h = 920, 74
    Hh = 150 + max(1, len(rows)) * row_h + 90
    p = Paper(W_, Hh, "#fff8ec")
    p.rect(0, 0, W_, 6, O)
    from datetime import datetime
    aylar = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
    dt = datetime.strptime(day, "%Y-%m-%d")
    p.text(32, 24, f"Gün sonu karnesi · {dt.day} {aylar[dt.month - 1]} {dt.year}", 20, True, "#2b2b2b")
    total = sum(v for _, m in data.items() for k, v in m.items() if k != "onay")
    wait = sum(m.get("onay", 0) for m in data.values())
    p.text(32, 70, f"{len(data)} yazışma · toplam çalışma {fmt_min(total)}" + (f" · seni beklediler {fmt_min(wait)}" if wait >= 1 else ""),
           11, False, "#8a6a5a")
    if not rows:
        p.text(32, 160, "Bugün kayıtlı iş yok (karne hook'un tuttuğu günlükten hesaplanır).", 11, False, "#8a8a8a")
    stand = a_yuru()[1]
    maxm = max([sum(m.values()) for _, m in rows] or [1])
    used = set()
    for n, (sid, mins) in enumerate(rows):
        y = 120 + n * row_h
        info = titles.get(sid) or {}
        title = info.get("title") or sid[:8]
        acc = pick_accessories(rules, groups.get(info.get("local", ""), ""), title, "")
        g = Grid(); g.p = [list(r) for r in stand.p]
        draw_accessories(g, acc, 0, False, 0, "bosta")
        p.sprite(g, 14, y - 30, 3)
        if n == 0 and len(rows) > 1:
            p.text(24, y + 46, "en çalışkan", 7, True, "#b4532f")
        p.text(108, y + 2, title, 11, True, "#2b2b2b", 380)
        x = 108
        bar_w = 560
        for k in sorted([k for k in mins if k in KARNE_RENK], key=lambda k: -mins[k]):
            w = max(2, int(bar_w * mins[k] / maxm))
            p.rect(x, y + 32, w, 16, KARNE_RENK[k])
            x += w
            used.add(k)
        top3 = ", ".join(f"{KARNE_AD[k]} {fmt_min(v)}" for k, v in sorted(mins.items(), key=lambda kv: -kv[1])[:3])
        p.text(108, y + 50, top3, 8, False, "#8a8a8a", 700)
        p.text(W_ - 150, y + 28, fmt_min(sum(v for k, v in mins.items() if k != "onay")), 13, True, "#b4532f")
    ly = Hh - 70
    lx = 32
    for k in [k for k in KARNE_RENK if k in used]:
        p.rect(lx, ly + 4, 12, 12, KARNE_RENK[k])
        tw, _ = p.text(lx + 16, ly, KARNE_AD[k], 9, False, "#5a4a40")
        lx += tw + 36
        if lx > W_ - 120:
            lx, ly = 32, ly + 24
    p.save(out); p.close()
    summary = f"📊 Gün sonu karnesi · {len(data)} yazışma · toplam {fmt_min(total)}"
    if rows:
        summary += f"\nEn çalışkan: {(titles.get(rows[0][0]) or {}).get('title') or rows[0][0][:8]}"
    return summary


def tg_command(png, text, dry=False):
    if FROZEN:
        return [sys.executable, "--tg", png, "--metin", text] + (["--dene"] if dry else [])
    return [sys.executable, "-I", TG_SCRIPT, png, "--metin", text] + (["--dene"] if dry else [])


def tg_send(png, text, dry=False):
    """Packaged mode's own sender: telegram.json = {"token": ..., "chat_id": ...}. Never prints the token."""
    import urllib.request, uuid, mimetypes
    logf = os.path.join(HERE, "tg.log")

    def note(status):
        with open(logf, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{status}\t{os.path.basename(png)}\t{text.splitlines()[0][:90]}\n")
    if dry:
        note("dene")
        return True
    cfg = load_json(os.path.join(HERE, "telegram.json"), {})
    if not cfg.get("token") or not cfg.get("chat_id"):
        note("kurulu değil")
        return False
    video = png.lower().endswith((".mp4", ".mov"))
    method, field = ("sendVideo", "video") if video else ("sendPhoto", "photo")
    b = uuid.uuid4().hex
    body = b""
    extra = []
    if video:
        try:
            import subprocess
            r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=width,height:format=duration", "-of", "json", png],
                               capture_output=True, text=True, creationflags=0x08000000)
            d = json.loads(r.stdout)
            extra = [("width", str(d["streams"][0]["width"])), ("height", str(d["streams"][0]["height"])),
                     ("duration", str(int(round(float(d["format"]["duration"]))))), ("supports_streaming", "true")]
        except Exception:
            extra = [("supports_streaming", "true")]
    for k, v in [("chat_id", str(cfg["chat_id"])), ("caption", text[:1024])] + extra:
        body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    ctype = mimetypes.guess_type(png)[0] or "application/octet-stream"
    body += (f'--{b}\r\nContent-Disposition: form-data; name="{field}"; filename="{os.path.basename(png)}"\r\n'
             f"Content-Type: {ctype}\r\n\r\n").encode() + open(png, "rb").read() + f"\r\n--{b}--\r\n".encode()
    try:
        req = urllib.request.Request(f"https://api.telegram.org/bot{cfg['token']}/{method}", data=body,
                                     headers={"Content-Type": f"multipart/form-data; boundary={b}"})
        with urllib.request.urlopen(req, timeout=300) as r:
            ok = json.loads(r.read()).get("ok")
        note(("gönderildi (video)" if video else "gönderildi (foto)") if ok else "HATA")
        return bool(ok)
    except Exception as ex:
        note(f"HATA {type(ex).__name__}")
        return False


def send_telegram(png, text, dry=False):
    """Sends in the background; never blocks the animation."""
    try:
        import subprocess
        args = tg_command(png, text, dry)
        subprocess.Popen(args, creationflags=0x08000000, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, close_fds=True)
        log("telegram", os.path.basename(png), "dene" if dry else "gönderildi")
    except Exception as ex:
        log("telegram hata", repr(ex))


# ---------------------------------------------------------------- night reel
REELS_DIR = os.path.join(HERE, "reels")
RW, RH, RFPS = 540, 960, 24          # drawn at half size, scaled up 2x (pixel art stays crisp)
REEL_ANIM = {"video": "video", "kod": "kod", "arama": "arama", "okuma": "okuma", "gorsel": "gorsel", "ses": "ses",
             "telegram": "telegram", "plan": "plan", "ajan": "ajan", "kurulum": "kurulum", "3d": "3d",
             "calisma": "calisma", "dusun": "dusun", "hatirla": "hatirla", "sikistirma": "sikistirma",
             "hata": "hata", "onay": "onay"}
PASTEL = ["#ffe3d3", "#dff1ff", "#e6f7df", "#f3e5ff", "#fff3c9"]
AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


def make_tune(path, seconds):
    """A small looping chiptune bed: square-wave arpeggios over a soft bass."""
    import wave
    sr = 22050
    notes = [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.0, 698.46,
             523.25, 659.25, 783.99, 1046.5, 783.99, 659.25, 587.33, 493.88]
    bass = [130.81, 130.81, 146.83, 146.83, 130.81, 130.81, 123.47, 123.47]
    step = 0.18
    n = int(sr * seconds)
    out = bytearray()
    for i in range(n):
        t = i / sr
        k = int(t / step)
        local = (t % step) / step
        f = notes[k % len(notes)]
        env = (1 - local) ** 2
        v = (0.5 if math.sin(2 * math.pi * f * t) > 0 else -0.5) * env * 0.16
        b = bass[(k // 2) % len(bass)]
        v += math.sin(2 * math.pi * b * t) * 0.14
        fade = min(1.0, t / 0.4, (seconds - t) / 1.2)
        out += struct.pack("<h", int(max(-1, min(1, v * fade)) * 32767))
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(out))


class Frame(Paper):
    """Paper with fast fills (row copies) for drawing many frames."""

    def __init__(self, w, h, bg):
        super().__init__(w, h, bg)
        self.bg_bytes = None

    def fast_rect(self, x, y, w, h, col):
        x0, x1 = max(0, int(x)), min(self.w, int(x + w))
        if x1 <= x0:
            return
        r, g, b = hex_rgb(col) if isinstance(col, str) else col
        row = bytes((b, g, r, 255)) * (x1 - x0)
        base = self.ct.addressof(self.buf)
        for yy in range(max(0, int(y)), min(self.h, int(y + h))):
            self.ct.memmove(base + (yy * self.w + x0) * 4, row, len(row))

    def sprite(self, g, x, y, scale):
        for j, row in enumerate(g.p):
            i = 0
            while i < len(row):
                col = row[i]
                if not col:
                    i += 1
                    continue
                k = i
                while k + 1 < len(row) and row[k + 1] == col:
                    k += 1
                self.fast_rect(x + i * scale, y + j * scale, (k - i + 1) * scale, scale, col)
                i = k + 1

    def clear(self, col):
        self.fast_rect(0, 0, self.w, self.h, col)

    def bgra(self):
        return bytes(self.buf)

    def center_text(self, y, s, pt, bold, col, max_w=None):
        max_w = max_w or self.w - 60
        w, h = self.text(0, 0, s, pt, bold, col, max_w, measure=True)
        self.text((self.w - w) / 2, y, s, pt, bold, col, max_w)
        return h


def reel_story(day, titles, rules, groups):
    data = karne_data(day)
    rows = sorted(data.items(), key=lambda kv: -sum(v for k, v in kv[1].items() if k not in ("onay",)))
    out = []
    for sid, mins in rows[:4]:
        info = titles.get(sid) or {}
        title = info.get("title") or "Bir yazışma"
        acc = pick_accessories(rules, groups.get(info.get("local", ""), ""), title, "")
        work = {k: v for k, v in mins.items() if k in REEL_ANIM and k not in ("onay", "hata")}
        top = max(work, key=work.get) if work else "calisma"
        out.append({"title": title, "acc": acc, "anim": REEL_ANIM.get(top, "calisma"),
                    "total": sum(work.values()), "top": sorted(work.items(), key=lambda kv: -kv[1])[:3]})
    total = sum(sum(v for k, v in m.items() if k not in ("onay",)) for m in data.values())
    return out, total, len(data)


def make_reel(day, out_mp4, tmpdir, titles, rules, groups):
    """Draws the day's reel frame by frame and pipes it to ffmpeg."""
    import subprocess
    from datetime import datetime
    story, total, count = reel_story(day, titles, rules, groups)
    if not story:
        return None
    dt = datetime.strptime(day, "%Y-%m-%d")
    date_txt = f"{dt.day} {AYLAR[dt.month - 1]} {dt.year}"
    intro, per, outro = 3.0, 3.6, 3.4
    seconds = intro + per * len(story) + outro
    os.makedirs(tmpdir, exist_ok=True)
    wav = os.path.join(tmpdir, "muzik.wav")
    make_tune(wav, seconds)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{RW}x{RH}", "-r", str(RFPS),
           "-i", "-", "-i", wav, "-vf", "scale=1080:1920:flags=neighbor", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
           out_mp4]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=0x08000000)
    fr = Frame(RW, RH, "#ffffff")
    anims = {}

    def frames_of(name):
        if name not in anims:
            anims[name] = ANIMS[name]()
        return anims[name]

    def clawd_at(name, n, acc, x, y, scale):
        fs = frames_of(name)
        g = Grid(); g.p = [list(r) for r in fs[n % len(fs)].p]
        draw_accessories(g, acc, n, False, 0, name)
        fr.sprite(g, x, y, scale)

    stars = [((i * 97) % RW, (i * 53) % 420 + 40) for i in range(40)]
    nframes = int(seconds * RFPS)
    for f in range(nframes):
        t = f / RFPS
        if t < intro:                                   # title + everyone pops in
            fr.clear("#fff1e0")
            fr.fast_rect(0, 780, RW, 180, "#7cc36a"); fr.fast_rect(0, 780, RW, 8, "#5aa04c")
            fr.center_text(150, "Clawd'ların günü", 28, True, "#2b2b2b")
            fr.center_text(205, date_txt, 15, False, "#b4532f")
            fr.center_text(250, f"{count} yazışma · toplam {fmt_min(total)}", 12, False, "#8a6a5a")
            n = len(story)
            for i, s_ in enumerate(story):
                start = 0.3 + i * 0.35
                if t < start:
                    continue
                k = int((t - start) * 10)
                name = "pit" if k < 8 else "bosta"
                cx = int(RW / (n + 1) * (i + 1))
                clawd_at(name, k, s_["acc"], cx - 96, 780 - 144, 6)
        elif t < intro + per * len(story):              # one conversation at a time
            i = int((t - intro) / per)
            s_ = story[i]
            lt = t - intro - i * per
            fr.clear(PASTEL[i % len(PASTEL)])
            fr.fast_rect(0, 820, RW, 140, "#ffffff")
            fr.text(36, 60, f"{i + 1}/{len(story)}", 11, True, "#b4532f")
            h = fr.center_text(100, s_["title"], 22, True, "#2b2b2b", RW - 70)
            shown = min(1.0, lt / 1.0) * s_["total"]
            fr.center_text(120 + h, fmt_min(shown) + " çalıştı", 18, True, "#b4532f")
            chips = " · ".join(f"{KARNE_AD.get(k, k)} {fmt_min(v)}" for k, v in s_["top"])
            fr.center_text(165 + h, chips, 11, False, "#5a4a40", RW - 60)
            k = int(lt * 10)
            slide = int(max(0, 1 - lt / 0.25) * 300)
            clawd_at(s_["anim"], k, s_["acc"], (RW - 32 * 14) // 2 + slide, 820 - 24 * 14, 14)
        else:                                           # good night
            lt = t - intro - per * len(story)
            fr.clear("#1f2430")
            for i, (x, y) in enumerate(stars):
                if (f // 6 + i) % 5:
                    fr.fast_rect(x, y, 3, 3, "#fff6c8")
            fr.fast_rect(0, 800, RW, 160, "#2c3340")
            fr.center_text(170, "İyi geceler!", 30, True, "#ffffff")
            fr.center_text(230, f"Bugün toplam {fmt_min(total)} çalıştılar", 14, False, "#ffd9b3")
            if story:
                fr.center_text(265, f"En çalışkan: {story[0]['title']}", 12, False, "#f6c14b", RW - 60)
            n = len(story)
            for i, s_ in enumerate(story):
                cx = int(RW / (n + 1) * (i + 1))
                clawd_at("uyku", int(lt * 10) + i * 3, s_["acc"], cx - 96, 800 - 144, 6)
        ff.stdin.write(fr.bgra())
    ff.stdin.close()
    ff.wait()
    fr.close()
    return f"🎬 Clawd'ların günü · {date_txt}\n{count} yazışma · toplam {fmt_min(total)}" + \
        (f"\nEn çalışkan: {story[0]['title']}" if story else "")


def night_reel(dry=False, day=None):
    """Run by the scheduled task at 00:00: makes the reel of the last day Clawd
    was open (if it wasn't sent yet), sends it to Telegram, then deletes every
    temporary file it made."""
    import shutil
    settings = load_json(AYAR, {})
    sent = settings.setdefault("reels_gonderildi", [])
    opened = load_json(os.path.join(HERE, "acik_gunler.json"), [])
    today = time.strftime("%Y-%m-%d")
    days = [day] if day else [d for d in opened if d < today and d not in sent][-1:]
    if not days:
        log("gece özeti: gönderilecek gün yok (Clawd o gün açılmamış ya da zaten gönderildi)")
        return None
    d = days[0]
    os.makedirs(REELS_DIR, exist_ok=True)
    tmp = os.path.join(REELS_DIR, f"_gecici_{d}")
    out = os.path.join(REELS_DIR, f"clawd_gunu_{d}.mp4")
    titles, groups = desktop_titles({}), desktop_groups({})
    try:
        text = make_reel(d, out, tmp, titles, load_rules(), groups)
        if not text:
            log("gece özeti:", d, "için kayıtlı iş yok")
            return None
        if dry:
            log("gece özeti (deneme):", out)
        else:
            import subprocess
            r = subprocess.run(tg_command(out, text), creationflags=0x08000000)
            last = open(os.path.join(HERE, "tg.log"), encoding="utf-8").read().splitlines()[-1:] if \
                os.path.exists(os.path.join(HERE, "tg.log")) else []
            if not last or "gönderildi" not in last[0] or "(foto)" in last[0]:
                log("gece özeti: Telegram gönderemedi, geçici dosyalar duruyor:", tmp)
                return out
            sent.append(d)
            settings["reels_gonderildi"] = sent[-60:]
            save_json(AYAR, settings)
        return out
    finally:
        if os.path.isdir(tmp) and (dry or d in sent):
            shutil.rmtree(tmp, ignore_errors=True)      # the waste: music bed and anything half-made


def schedule_night_reel(exe_path=None):
    """Daily 00:00 Windows task (current user, no admin). Runs late if the PC was off."""
    import subprocess
    if FROZEN or exe_path:
        exe, arg = exe_path or sys.executable, "--gece-ozeti"
    else:
        exe = sys.executable.replace("python.exe", "pythonw.exe")
        arg = '-I "' + os.path.abspath(__file__) + '" --gece-ozeti'
    q = lambda v: "'" + v.replace("'", "''") + "'"
    ps = ("$a = New-ScheduledTaskAction -Execute " + q(exe) + " -Argument " + q(arg) + " -WorkingDirectory " + q(HERE) + ";"
          "$t = New-ScheduledTaskTrigger -Daily -At 00:00;"
          "$s = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
          "-ExecutionTimeLimit (New-TimeSpan -Minutes 30);"
          "Register-ScheduledTask -TaskName 'Clawd Gece Ozeti' -Action $a -Trigger $t -Settings $s "
          "-Description 'Clawd o gun acildiysa gunun reels ozetini Telegrama yollar' -Force | Out-Null; 'ok'")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                       creationflags=0x08000000)
    return r.stdout.strip() == "ok", r.stderr.strip()


# ---------------------------------------------------------------- windows
SURPRISE = 2.5                    # seconds both stay surprised after a stack
STACK_STAY = (40, 120)            # a stacked Clawd hops down after this long
CHAT_EVERY = (240, 600)           # seconds between chats (only idle Clawds)
CAT_EVERY = (1200, 3600)          # seconds between cat visits (very rare)
KUTLAMA_SN = 8                    # celebration length after a long job
LINE_SN = 2.4                     # each chat line stays this long
BUBBLE_BG = "#fff8ec"

MENU = [
    ("serbest", "Kafasına göre takılsın"), ("kedi", "Kedi sevsin"), ("yuru", "Yürüsün"),
    ("dans", "Dans etsin"), ("muzik", "Müzik dinlesin"), ("kitap", "Kitap okusun"),
    ("resim", "Resim yapsın"), ("sohbet", "Sohbet etsin"), ("kutla", "Kutlama yapsın"), ("uyu", "Uyusun"),
]
MODES = os.path.join(HERE, "modlar.json")

DIALOGS = [
    ["Selam!", "Aa, selam!", "Bugün ne yapıyoruz?", "Kod yazıyoruz galiba"],
    ["N'aber?", "Boştayım", "Ben de", "Kahve molası?"],
    ["Render bitti mi?", "Bakmadım ki", "Ben bakarım", "Sağ ol!"],
    ["Bugün çok çalıştık", "Hem de nasıl", "Uyku vakti mi?", "Az sonra..."],
    ["Kediyi gördün mü?", "Hangi kedi?", "Gri olan", "Çok tatlıydı"],
    ["Hangi yazışmadasın?", "Söylesem inanmazsın", "Hehe", "Gizli iş!"],
]


_LOGGED = {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    now = time.time()
    if now - _LOGGED.get(msg, 0) < 60:       # the same line at most once a minute
        return
    _LOGGED[msg] = now
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")
    except Exception:
        pass


def work_area():
    import ctypes
    from ctypes import wintypes
    r = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
    bottom = r.bottom
    # The work area ignores an auto-hidden taskbar; stand on its top edge anyway.
    class ABD(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uCallbackMessage", wintypes.UINT),
                    ("uEdge", wintypes.UINT), ("rc", wintypes.RECT), ("lParam", wintypes.LPARAM)]
    try:
        d = ABD(); d.cbSize = ctypes.sizeof(d)
        if ctypes.windll.shell32.SHAppBarMessage(5, ctypes.byref(d)) and d.uEdge == 3:
            bottom = min(bottom, d.rc.top)
    except Exception:
        pass
    return r.left, r.top, r.right, bottom


def popup(app, bg):
    import tkinter as tk
    w = tk.Toplevel(app.root)
    w.overrideredirect(True)
    w.attributes("-topmost", True)
    w.configure(bg=bg)
    app.track_window(w)
    return w


_DROP_PROCS = []


def accept_drops(widget, callback):
    """Windows file drops on a Tk widget (ctypes, no extra package)."""
    try:
        import ctypes
        from ctypes import wintypes
        u, sh = ctypes.windll.user32, ctypes.windll.shell32
        hwnd = widget.winfo_id()
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        u.CallWindowProcW.restype = LRESULT
        u.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.SetWindowLongPtrW.restype = ctypes.c_void_p
        u.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
        sh.DragQueryFileW.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_wchar_p, wintypes.UINT]
        sh.DragFinish.argtypes = [ctypes.c_void_p]
        old = [None]

        def proc(h, msg, wp, lp):
            if msg == 0x233:                       # WM_DROPFILES
                n = sh.DragQueryFileW(ctypes.c_void_p(wp), 0xFFFFFFFF, None, 0)
                files = []
                for i in range(n):
                    buf = ctypes.create_unicode_buffer(1024)
                    sh.DragQueryFileW(ctypes.c_void_p(wp), i, buf, 1024)
                    files.append(buf.value)
                sh.DragFinish(ctypes.c_void_p(wp))
                widget.after(1, lambda: callback(files))
                return 0
            return u.CallWindowProcW(old[0], h, msg, wp, lp)
        cb = WNDPROC(proc)
        _DROP_PROCS.append(cb)                     # keep the callback alive
        old[0] = u.SetWindowLongPtrW(hwnd, -4, ctypes.cast(cb, ctypes.c_void_p))
        sh.DragAcceptFiles(wintypes.HWND(hwnd), True)
    except Exception as ex:
        log("drop", repr(ex))


def set_capture_hidden(win, hidden):
    """WDA_EXCLUDEFROMCAPTURE: still on your screen, missing from shares and recordings."""
    try:
        import ctypes
        win.update_idletasks()
        hwnd = int(win.wm_frame(), 16)
        ctypes.windll.user32.SetWindowDisplayAffinity(ctypes.c_void_p(hwnd), 0x11 if hidden else 0)
    except Exception:
        pass


def running_processes():
    import ctypes
    from ctypes import wintypes

    class PE(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]
    k = ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = k.CreateToolhelp32Snapshot(2, 0)
    names = set()
    e = PE(); e.dwSize = ctypes.sizeof(PE)
    ok = k.Process32FirstW(ctypes.c_void_p(snap), ctypes.byref(e))
    while ok:
        names.add(e.szExeFile.lower())
        ok = k.Process32NextW(ctypes.c_void_p(snap), ctypes.byref(e))
    k.CloseHandle(ctypes.c_void_p(snap))
    return names


CLOUD_W, CLOUD_H = 250, 170


def cloud_mask(cw=CLOUD_W, ch=CLOUD_H):
    """0 outside, 1 dark outline, 2 white rim, 3 film. A fluffy cloud: an
    ellipse with puffs all around its edge."""
    cx, cy, rx, ry = cw / 2, ch / 2, cw / 2 - 26, ch / 2 - 24
    puffs = [(cx + rx * math.cos(2 * math.pi * k / 14), cy + ry * math.sin(2 * math.pi * k / 14), 22 + 5 * (k % 3 == 0))
             for k in range(14)]

    def inside(x, y):
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:
            return True
        return any((x - px) ** 2 + (y - py) ** 2 <= r * r for px, py, r in puffs)
    m = [[1 if inside(x, y) else 0 for x in range(cw)] for y in range(ch)]
    out = [[0] * cw for _ in range(ch)]
    for y in range(ch):
        for x in range(cw):
            if not m[y][x]:
                continue
            def ring(d):
                return all(0 <= y + dy < ch and 0 <= x + dx < cw and m[y + dy][x + dx]
                           for dy in (-d, 0, d) for dx in (-d, 0, d))
            out[y][x] = 3 if ring(5) else (2 if ring(2) else 1)
    return out


def make_cloud_frames(force=False):
    """ani/ani_35mm.mp4 -> ani/bulut_###.png: the film filling a cloud shape."""
    import subprocess
    src = os.path.join(HERE, "ani", "ani_35mm.mp4")
    first = os.path.join(HERE, "ani", "bulut_001.png")
    if not os.path.exists(src):
        return False
    if not force and os.path.exists(first) and os.path.getmtime(first) > os.path.getmtime(src):
        return True
    cw, ch = CLOUD_W, CLOUD_H
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf",
                          f"fps=10,scale={cw}:{ch}:force_original_aspect_ratio=increase,crop={cw}:{ch}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True,
                         creationflags=0x08000000).stdout
    mask = cloud_mask()
    key, wh, edge = hex_rgb(KEY), (255, 255, 255), (59, 59, 59)
    size = cw * ch * 3
    for n in range(len(raw) // size):
        fr = raw[n * size:(n + 1) * size]
        rows = []
        for y in range(ch):
            row = bytearray()
            for x in range(cw):
                m = mask[y][x]
                if m == 3:
                    i = (y * cw + x) * 3
                    row += fr[i:i + 3]
                else:
                    row += bytes(key if m == 0 else (edge if m == 1 else wh))
            rows.append(bytes(row))
        write_png(os.path.join(HERE, "ani", f"bulut_{n + 1:03d}.png"), cw, ch, rows)
    return True


def cloud_puffs(fw, fh, cw, ch, n=16):
    """Circles around the film frame so it sits in a fluffy thought cloud."""
    out = []
    for k in range(n):
        a = 2 * math.pi * k / n
        r = 22 + 6 * (k % 3 == 0)
        out.append((cw / 2 + (fw / 2 + 6) * math.cos(a), ch / 2 + (fh / 2 + 5) * math.sin(a), r))
    return out


class Clawd:
    def __init__(self, app, sid, st):
        import tkinter as tk
        self.app, self.sid, self.st = app, sid, st
        S = app.scale
        self.w, self.h = W * S, H * S
        self.win = tk.Toplevel(app.root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        if not app.snapshot:
            self.win.attributes("-transparentcolor", KEY)
        app.track_window(self.win)
        self.cv = tk.Canvas(self.win, width=self.w, height=self.h, bg=KEY, highlightthickness=0, bd=0)
        self.cv.pack()
        self.item = self.cv.create_image(0, 0, anchor="nw")
        self.x = float(app.free_x(app.area[0], app.area[2] - self.w))
        self.y = float(app.ground())
        self.vy = 0.0
        self.dir = random.choice((-1, 1))
        self.anim, self.fi = "pit", 0
        self.last_frame = ("pit", 0, False)
        self.spawning = True
        self.shown = st.get("kategori", "bosta")
        self.shown_since = time.time()
        self.pending = None
        self.leaving = self.removing = False
        self.wander = 0
        self.drag = None
        self.base, self.rel, self.hop_at = None, 0.0, 0.0
        self.surprise_until = 0.0
        self.social = None
        self.bubble = self.tip = self.speech = None
        self.tip_hide = None
        self.speech_text, self.speech_until = "", 0.0
        self.anchors = {}
        self.desk = {}                 # desktop app info for this conversation
        self.mode = None               # right-click "always do this"
        self.play = None               # right-click "do this once"
        self.fun = None                # what the current fun step is
        self.menu = None
        self.badge = self.cv.create_oval(0, 0, 0, 0, fill="", outline="", width=0)
        self.place()
        self.cv.bind("<ButtonPress-1>", self.on_press)
        self.cv.bind("<B1-Motion>", self.on_motion)
        self.cv.bind("<ButtonRelease-1>", self.on_release)
        self.cv.bind("<Enter>", self.on_enter)
        self.cv.bind("<Leave>", self.on_leave)
        self.cv.bind("<ButtonPress-3>", self.on_menu)
        self.cv.bind("<Double-Button-1>", self.open_chat)
        if not app.snapshot:
            app.root.after(200, lambda: accept_drops(self.cv, self.on_drop))
        self.cv.bind("<Double-Button-3>", self.show_usage)
        self.click_job = None
        self.usage_win = None
        self.acc = ()
        self._img = self._pos = self._badge = None
        self.flag_prev, self.flag_since, self.prev_cat = "init", time.time(), None
        self.memory = None
        self.memory_until = 0.0

    # ---- state
    def alive(self):
        return not (self.leaving or self.removing)

    def update_state(self, st):
        self.st = st
        cat = st.get("kategori", "bosta")
        if cat == "cikis":
            self.leave()
            return
        if cat != "bosta" and self.social:
            self.end_social()
        now = time.time()
        if cat != self.shown:
            if cat in ("onay", "hata") or now - self.shown_since >= MIN_HOLD:
                self.set_shown(cat)
            else:
                self.pending = cat

    def set_shown(self, cat):
        if self.leaving:              # a leaving Clawd keeps walking off
            self.pending = None
            return
        self.shown, self.shown_since, self.pending = cat, time.time(), None

    def leave(self):
        if not self.leaving:
            self.leaving = True
            self.shown, self.pending = "cikis", None
            self.end_social()
            self.unstack()
            self.app.drop_riders(self)
            mid = (self.app.area[0] + self.app.area[2]) / 2
            self.dir = -1 if self.x + self.w / 2 < mid else 1
            self.hide_bubble(); self.hide_tip()

    def dismiss(self):
        """'Bu Clawd'u kaldır': pops away; comes back only after a refresh."""
        self.app.dismissed.add(self.sid)
        self.app.sound("kaldir")
        self.removing = True
        self.end_social()
        self.unstack()
        self.app.drop_riders(self)
        self.hide_bubble(); self.hide_tip(); self.hide_speech()

    def flag(self):
        """The desktop sidebar dot: 'sari' (needs you), 'mavi' (unread) or None."""
        if self.shown == "onay":
            return "sari"
        if self.shown not in ("bosta", "kutlama"):
            return None
        if not self.desk.get("unread"):
            return None            # you already looked: the sidebar shows no dot either
        return "sari" if self.desk.get("ask") else "mavi"

    def current_cat(self):
        cat = self.shown
        age = time.time() - self.st.get("zaman", time.time())
        if cat == "kutlama" and age > KUTLAMA_SN:
            cat = "bosta"
        if cat == "bosta":
            fl = self.flag()
            if fl == "sari":
                return "bekliyor"
            if fl == "mavi":
                return "bitti"
            if age > (60 if self.app.night() else SLEEP_AFTER):
                cat = "uyku"
        return cat

    def free_time(self):
        """Idle enough that right-click games may run."""
        return self.alive() and not self.spawning and self.current_cat() in ("bosta", "uyku", "bitti")

    def is_idle(self):
        return (self.alive() and not self.spawning and not self.drag and not self.social and not self.base
                and not self.bubble and not self.mode and not self.play and not self.menu
                and self.current_cat() == "bosta" and time.time() >= self.surprise_until)

    # ---- stacking
    def head(self):
        """Screen x of the body centre and y of the body top in the current frame."""
        cx, top = self.app.anchor(*self.last_frame)
        S = self.app.scale
        return self.x + cx * S, self.y + top * S

    def floor(self):
        if self.base:
            hat = HAT_H.get(dict(self.base.acc).get("kafa"), 0)
            return self.base.head()[1] - (H + hat) * self.app.scale
        return self.app.ground()

    def unstack(self, hop=False):
        b = self.base
        if not b:
            return
        self.base = None
        if hop:
            side = (1 if self.rel >= 0 else -1) if abs(self.rel) > 1 else random.choice((-1, 1))
            self.x = b.head()[0] - self.w / 2 + side * self.w * 0.6
            self.vy = -2.2 * self.app.scale
            self.dir = side

    def try_stack(self):
        cx = self.x + self.w / 2
        best = None
        for o in self.app.clawds.values():
            if o is self or not o.alive() or o.spawning:
                continue
            b, cyc = o, False
            while b:
                if b is self:
                    cyc = True
                    break
                b = b.base
            if cyc:
                continue
            hx, hy = o.head()
            if abs(hx - cx) < self.w * 0.45 and self.y + self.h < hy + 6 * self.app.scale:
                if best is None or o.y < best.y:
                    best = o
        if not best:
            return
        now = time.time()
        self.base = best
        self.rel = max(-self.w * 0.3, min(self.w * 0.3, cx - best.head()[0]))
        self.hop_at = now + random.uniform(*STACK_STAY)
        for c in (self, best):
            c.end_social()
            c.surprise_until = now + SURPRISE
            c.wander = 0

    # ---- social
    def end_social(self):
        s, self.social = self.social, None
        if s and s.get("type") == "chat":
            p = s["partner"]
            if p.social and p.social.get("partner") is self:
                p.social = None
                p.hide_speech()
        self.hide_speech()

    def social_step(self, now):
        s = self.social
        if s["type"] == "kedi":
            if self.anim == "kedi" and self.fi >= len(self.app.frames("kedi")):
                self.social = None
                return None, 0, None
            return "kedi", 0, None
        p = s["partner"]
        if not p.alive() or not p.social or p.social.get("partner") is not self or self.base or p.base:
            self.end_social()
            return None, 0, None
        dx = (p.x + p.w / 2) - (self.x + self.w / 2)
        self.dir = 1 if dx > 0 else -1
        if s["phase"] == "approach":
            if abs(dx) > self.w * 0.75:
                return "yuru", 0.6, None
            s["phase"] = "ready"
        if s["phase"] == "ready":
            ps = p.social
            if ps["phase"] == "ready":
                for c in (self, p):
                    c.social.update(phase="talk", start=now, until=now + len(s["lines"]) * LINE_SN + 0.6)
            elif ps["phase"] != "talk":
                return "bosta", 0, None
        if now > s["until"]:
            self.end_social()
            return None, 0, None
        idx = int((now - s["start"]) / LINE_SN)
        speaking = idx < len(s["lines"]) and idx % 2 == s["role"]
        if speaking and s.get("said") != idx:
            s["said"] = idx
            self.say(s["lines"][idx], LINE_SN - 0.2)
        return "sohbet", 0, (self.fi % 20) + (0 if speaking else 20)

    # ---- per frame
    def tick(self):
        app, S, now = self.app, self.app.scale, time.time()
        if self.pending and now - self.shown_since >= MIN_HOLD:
            self.set_shown(self.pending)
        name, speed, fixed = None, 0.0, None
        if self.removing:
            name = "pop"
            if self.anim == "pop" and self.fi >= len(app.frames("pop")):
                return False
        elif self.drag and self.drag.get("moved"):
            name = "tutul"
        elif self.spawning:
            name = "pit"
            if self.anim == "pit" and self.fi >= len(app.frames("pit")):
                self.spawning, name = False, None
        if name is None and now < self.surprise_until:
            name = "saskin"
        if name is None and self.social:
            name, speed, fixed = self.social_step(now)
        if name is None and (self.play or self.mode) and self.free_time() and not self.drag:
            name, speed, fixed = self.fun_step(now)
        elif not (self.play or self.mode):
            self.fun = None
        if name is None:
            cat = self.current_cat()
            name = CAT_ANIM.get(cat, cat)
            if cat in WALKING:
                speed = 2.0 if self.leaving else 0.5
            elif cat == "bosta" and (self.wander > 0 or random.random() < 0.004):
                if self.wander <= 0:
                    self.wander = random.randint(20, 50)
                    self.dir = random.choice((-1, 1))
                self.wander -= 1
                name, speed = "yuru", 0.5
        # a stacked Clawd hops down after a while
        if self.base and not self.drag:
            if not self.base.alive():
                self.unstack()
            elif now > self.hop_at and name not in ("saskin", "pit", "tutul"):
                self.unstack(hop=True)
        # walking
        if speed and not self.drag and self.y >= self.floor() - 0.5:
            step = self.dir * speed * S
            if self.base:
                self.rel += step
                if abs(self.rel) > self.w * 0.55:      # walked off the other's head
                    self.base = None
            else:
                self.x += step
                left, right = app.area[0], app.area[2] - self.w
                if self.leaving:
                    if self.x < left - self.w or self.x > right + self.w:
                        return False
                elif self.x < left or self.x > right or (not self.social and random.random() < 0.005):
                    if not self.social:
                        self.dir *= -1
                    self.x = max(left, min(right, self.x))
        if self.base and not self.drag:
            self.x = self.base.head()[0] + self.rel - self.w / 2
        # frame (calm animations run at half speed: half the redraws)
        if name == self.anim and name in CALM and app.tick_n % 2 and fixed is None:
            name = None
        if name is not None:
            self.draw_frame(name, fixed)
        self.post_frame(now, S)
        return True

    def draw_frame(self, name, fixed):
        app = self.app
        if name != self.anim:
            self.anim, self.fi = name, 0
        frames = app.frames(name)
        i = fixed if fixed is not None else self.fi % len(frames)
        flip = name in FLIPPABLE and self.dir < 0
        img = app.image(name, i, flip, self.acc, app.sweat)
        if img is not self._img:
            self.cv.itemconfigure(self.item, image=img)
            self._img = img
        self.last_frame = (name, i, flip)
        self.draw_badge()
        self.fi += 1

    def post_frame(self, now, S):
        # gravity (also carries a rider when its base is lifted)
        if not self.drag:
            f = self.floor()
            if self.base and self.y > f:
                self.y, self.vy = f, 0.0
            elif self.y < f or self.vy:
                self.vy += 0.8 * S
                self.y = min(f, self.y + self.vy)
                if self.y >= f:
                    self.vy = 0.0
        self.place()
        if self.bubble:
            self.place_bubble()
        if self.tip:
            self.place_tip()
        if self.menu and now > self.menu_until:
            self.close_menu()
        remembering = self.alive() and self.current_cat() == "hatirla"
        if remembering and not self.memory:
            self.show_memory()
        elif self.memory:
            if not remembering and now > self.memory_until:
                self.hide_memory()
            else:
                self.place_memory()
        if self.usage_win:
            if now > self.usage_until:
                self.hide_usage()
            else:
                self.place_popup(self.usage_win, "usage", 0.3)
        if self.speech:
            if now > self.speech_until:
                self.hide_speech()
            else:
                self.place_speech()
        return True

    # ---- sidebar dot, mirrored on the Clawd
    def draw_badge(self):
        fl = self.flag() if self.alive() else None
        state = (fl, (self.app.tick_n // 5) % 2 if fl else 0)
        if state == self._badge:
            return
        self._badge = state
        if not fl:
            self.cv.coords(self.badge, 0, 0, 0, 0)
            self.cv.itemconfigure(self.badge, fill="", outline="")
            return
        S = self.app.scale
        r = 2.5 * S if (self.app.tick_n // 5) % 2 else 2 * S
        cx, cy = 4 * S, 4 * S
        self.cv.coords(self.badge, cx - r, cy - r, cx + r, cy + r)
        self.cv.itemconfigure(self.badge, fill=BLUE if fl == "mavi" else AMBER, outline=WH, width=max(1, S // 2))
        self.cv.tag_raise(self.badge)

    # ---- right-click games
    def fun_step(self, now):
        """Returns (anim, speed, fixed frame) for the chosen game, or Nones."""
        act = (self.play or {}).get("act") or self.mode
        if self.play and now > self.play["until"] and not self.social:
            self.play = None
            act = self.mode
            if not act:
                return None, 0, None
        if act == "serbest":
            if not self.fun or now > self.fun["until"]:
                partner = self.app.nearest_idle(self)
                choices = [("yuru", 30), ("bosta", 18), ("dans", 10), ("muzik", 10), ("kitap", 10), ("resim", 8),
                           ("kedi", 7)] + ([("sohbet", 6)] if partner else [])
                pick = random.choices([c for c, _ in choices], [w for _, w in choices])[0]
                self.fun = {"act": pick, "until": now + random.uniform(6, 15)}
                if pick == "yuru":
                    self.dir = random.choice((-1, 1))
            act = self.fun["act"]
        else:
            self.fun = {"act": act, "until": now + 1}
        if act == "kedi":
            if not self.social and now >= (self.fun or {}).get("cat_at", 0):
                if self.play and self.play.get("act") == "kedi" and self.play.get("done"):
                    self.play = None
                    return None, 0, None
                self.social = {"type": "kedi"}
                if self.play:
                    self.play["done"] = True
                    self.play["until"] = now + 9
            return "bosta", 0, None
        if act == "sohbet":
            if not self.social:
                p = self.app.nearest_idle(self)
                if p:
                    self.app.start_chat(self, p)
                    if self.play:
                        self.play["until"] = now + 14
                elif not self.speech:
                    self.say("Kimse yok :(", 2.5)
                    if self.play:
                        self.play = None
            return "bosta", 0, None
        if act == "yuru":
            return "yuru", 0.5, None
        return {"dans": "dans", "muzik": "ses", "kitap": "okuma", "resim": "gorsel", "kutla": "kutlama",
                "uyu": "uyku", "bosta": "bosta"}.get(act, "bosta"), 0, None

    def cancel_cat(self):
        if self.social and self.social.get("type") == "kedi":
            self.social = None

    def do_once(self, act):
        self.cancel_cat()
        self.play = {"act": act, "until": time.time() + (60 if act == "serbest" else 10)}
        self.fun = None
        self.close_menu()

    def toggle_mode(self, act):
        self.set_mode(None if self.mode == act else act)
        self.close_menu()

    def set_mode(self, act):
        self.cancel_cat()
        self.mode, self.play, self.fun = act, None, None
        self.app.save_modes()

    def stop_fun(self):
        self.set_mode(None)
        self.close_menu()

    def on_menu(self, e):
        import tkinter as tk
        self.app.touch()
        self.close_menu(); self.hide_usage()
        self.hide_tip(); self.hide_bubble()
        m = popup(self.app, O)
        fr = tk.Frame(m, bg=BUBBLE_BG)
        fr.pack(padx=2, pady=2)
        free = self.free_time()
        tk.Label(fr, text=self.label(), bg=BUBBLE_BG, fg="#2b2b2b", font=("Segoe UI", 9, "bold"),
                 wraplength=260, justify="left").pack(anchor="w", padx=10, pady=(8, 0))
        hint = ("Yazıya tıkla: bir kez yapar · Kutu: hep yapar" if free else
                f"Şu an meşgul ({TEXT.get(self.current_cat(), '')}). Kutu işaretlersen iş bitince başlar.")
        tk.Label(fr, text=hint, bg=BUBBLE_BG, fg="#8a8a8a", font=("Segoe UI", 8), wraplength=260,
                 justify="left").pack(anchor="w", padx=10, pady=(0, 6))
        for act, text in MENU:
            row = tk.Frame(fr, bg=BUBBLE_BG)
            row.pack(fill="x", padx=6)
            on = self.mode == act
            box = tk.Label(row, text="☑" if on else "☐", bg=BUBBLE_BG, fg=O if on else "#6b6b6b",
                           font=("Segoe UI Symbol", 12), cursor="hand2", width=2)
            box.pack(side="left")
            box.bind("<Button-1>", lambda e, a=act: self.toggle_mode(a))
            lab = tk.Label(row, text=text, bg=BUBBLE_BG, fg="#2b2b2b" if free else "#a8a8a8",
                           font=("Segoe UI", 9), anchor="w", cursor="hand2" if free else "arrow", padx=4, pady=2)
            lab.pack(side="left", fill="x", expand=True)
            if free:
                lab.bind("<Button-1>", lambda e, a=act: self.do_once(a))
                lab.bind("<Enter>", lambda e, l=lab: l.configure(bg="#f1dfcd"))
                lab.bind("<Leave>", lambda e, l=lab: l.configure(bg=BUBBLE_BG))
        tk.Frame(fr, height=1, bg="#e8d8c8").pack(fill="x", padx=10, pady=(6, 4))
        share = {"oto": "🙈  Paylaşımda gizle: otomatik (Zoom/OBS)", "hep": "🙈  Paylaşımda gizle: hep",
                 "kapali": "🙈  Paylaşımda gizle: kapalı"}[self.app.settings.get("paylasim_gizle", "oto")]
        for text, cmd in ((share, self.app.cycle_sharing), ("📊  Bugünün karnesi", self.app.open_karne),
                          ("🔊  Sesler açık (kapat)" if self.app.settings.get("ses", True) else "🔇  Sesler kapalı (aç)",
                           self.app.toggle_sound)):
            lab = tk.Label(fr, text=text, bg=BUBBLE_BG, fg="#2b2b2b", font=("Segoe UI", 9), anchor="w",
                           cursor="hand2", padx=10, pady=2)
            lab.pack(fill="x")
            lab.bind("<Button-1>", lambda e, c=cmd: (self.close_menu(), c()))
            lab.bind("<Enter>", lambda e, l=lab: l.configure(bg="#f1dfcd"))
            lab.bind("<Leave>", lambda e, l=lab: l.configure(bg=BUBBLE_BG))
        tk.Label(fr, text="Çift tık: yazışmayı aç · Çift sağ tık: token kullanımı", bg=BUBBLE_BG, fg="#a08a7a",
                 font=("Segoe UI", 8), anchor="w", padx=10).pack(fill="x", pady=(2, 0))
        if self.mode or self.play:
            stop = tk.Label(fr, text="■  Durdur, normale dön", bg=BUBBLE_BG, fg="#b4532f", font=("Segoe UI", 9, "bold"),
                            cursor="hand2", anchor="w", padx=10, pady=4)
            stop.pack(fill="x", pady=(4, 6))
            stop.bind("<Button-1>", lambda e: self.stop_fun())
        else:
            tk.Frame(fr, height=6, bg=BUBBLE_BG).pack()
        m.bind("<Escape>", lambda e: self.close_menu())
        m.bind("<FocusOut>", lambda e: self.close_menu())
        m.update_idletasks()
        mw, mh = m.winfo_reqwidth(), m.winfo_reqheight()
        x = min(max(self.app.area[0], e.x_root), self.app.area[2] - mw)
        y = max(self.app.area[1], e.y_root - mh)
        m.geometry(f"+{x + self.app.ox}+{y}")
        self.menu = m
        self.menu_until = time.time() + 20
        try:
            m.focus_force()
        except Exception:
            pass

    def close_menu(self):
        if self.menu:
            try:
                self.menu.destroy()
            except Exception:
                pass
            self.menu = None

    def place(self):
        pos = (int(self.x) + self.app.ox, int(self.y))
        if pos != getattr(self, "_pos", None):   # moving a window costs; skip when it stands still
            self._pos = pos
            self.win.geometry(f"{self.w}x{self.h}+{pos[0]}+{pos[1]}")

    def place_popup(self, win, key, rel_bottom):
        bw, bh = win.winfo_reqwidth(), win.winfo_reqheight()
        cx = self.x + self.w / 2
        x = int(max(self.app.area[0], min(self.app.area[2] - bw, cx - bw / 2)))
        y = int(self.y + self.h * rel_bottom - bh)
        self.anchors[key] = (cx, self.y + self.h * rel_bottom)
        win.geometry(f"+{x + self.app.ox}+{y}")

    # ---- mouse
    def on_press(self, e):
        self.app.touch()
        self.drag = {"x": e.x_root, "y": e.y_root, "ox": e.x_root - self.x, "oy": e.y_root - self.y, "moved": False}

    def on_motion(self, e):
        d = self.drag
        if not d:
            return
        if not d["moved"] and abs(e.x_root - d["x"]) + abs(e.y_root - d["y"]) > 4:
            d["moved"] = True
            self.hide_tip(); self.hide_bubble()
            self.end_social()
            self.base = None
        if d["moved"]:
            self.x, self.y = e.x_root - d["ox"], min(self.app.ground(), e.y_root - d["oy"])
            self.vy = 0.0
            self.place()

    def on_release(self, e):
        d, self.drag = self.drag, None
        if d and not d["moved"]:
            if self.bubble:
                self.hide_bubble()
            else:
                self.hide_tip()
                # wait a moment: a second click means "open the conversation"
                self.click_job = self.win.after(280, self.single_click)
        elif d:
            self.try_stack()
            if self.y < self.floor():
                self.vy = 0.01

    def on_drop(self, paths):
        """Files dropped on a Clawd: open its conversation, put a ready message on the clipboard."""
        self.app.touch()
        text = ("Şu dosyaya bak: " if len(paths) == 1 else "Şu dosyalara bak:\n") + "\n".join(paths)
        try:
            self.app.root.clipboard_clear()
            self.app.root.clipboard_append(text)
        except Exception:
            pass
        self.open_chat()
        self.say("Yazışmayı açtım: Ctrl+V, sonra Enter!", 5)
        self.app.sound("dogum")

    def single_click(self):
        self.click_job = None
        self.show_bubble()

    def open_chat(self, e=None):
        """Double click: open this conversation in the Claude desktop app."""
        self.app.touch()
        if self.click_job:
            try:
                self.win.after_cancel(self.click_job)
            except Exception:
                pass
            self.click_job = None
        self.hide_bubble(); self.hide_tip()
        local = self.desk.get("local")
        if local and local.startswith("local_"):
            try:
                os.startfile(f"claude://code/continue?session={local}")
                self.say("Açıyorum!", 1.5)
                return
            except Exception as ex:
                log("open chat", repr(ex))
        self.say("Bu yazışmayı uygulamada bulamadım", 2.5)

    # ---- remembering: a short old-film memory plays in a cloud over the head
    def show_memory(self):
        import tkinter as tk
        frames = self.app.memory_frames()
        if not frames or self.memory:
            return
        cw, ch = frames[0].width(), frames[0].height()
        w = popup(self.app, KEY)
        if not self.app.snapshot:
            w.attributes("-transparentcolor", KEY)
        cv = tk.Canvas(w, width=cw, height=ch, bg=KEY, highlightthickness=0, bd=0)
        cv.pack()
        self.memory_item = cv.create_image(cw / 2, ch / 2, image=frames[0])
        self.memory_cv, self.memory, self.memory_i = cv, w, 0
        self.memory_until = time.time() + max(6, len(frames) / FPS)
        w.update_idletasks()
        self.place_memory()

    def place_memory(self):
        if not self.memory:
            return
        frames = self.app.memory_frames()
        self.memory_i = (self.memory_i + 1) % len(frames)
        self.memory_cv.itemconfigure(self.memory_item, image=frames[self.memory_i])
        bw, bh = self.memory.winfo_reqwidth(), self.memory.winfo_reqheight()
        x = int(max(self.app.area[0], min(self.app.area[2] - bw, self.x + self.w * 0.75 - bw / 2)))
        y = int(self.y + self.h * 0.35 - bh)
        self.anchors["memory"] = (x, y)
        self.memory.geometry(f"+{x + self.app.ox}+{y}")

    def hide_memory(self):
        if self.memory:
            try:
                self.memory.destroy()
            except Exception:
                pass
            self.memory = None

    def show_usage(self, e=None):
        """Double right click: 5-hour and weekly token usage as two rings."""
        import tkinter as tk
        self.app.touch()
        self.close_menu(); self.hide_bubble(); self.hide_tip(); self.hide_usage()
        u = read_usage()
        w = popup(self.app, O)
        fr = tk.Frame(w, bg=BUBBLE_BG)
        fr.pack(padx=2, pady=2)
        tk.Label(fr, text="Token kullanımı", bg=BUBBLE_BG, fg="#2b2b2b", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(10, 0))
        cv = tk.Canvas(fr, width=330, height=172, bg=BUBBLE_BG, highlightthickness=0)
        cv.pack(padx=8)
        for n, (name, key) in enumerate((("5 saatlik", "five_hour"), ("Haftalık", "seven_day"))):
            lim = (u or {}).get("limits", {}).get(key)
            cx, cy, r = 85 + n * 160, 66, 50
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#e5e0d8", width=14)
            if lim and lim["pct"] > 0:
                cv.create_arc(cx - r, cy - r, cx + r, cy + r, start=90, extent=-3.6 * min(lim["pct"], 99.9),
                              style="arc", outline=usage_color(lim["pct"]), width=14)
            cv.create_text(cx, cy, text=f"%{lim['pct']:.0f}" if lim else "?", font=("Segoe UI", 16, "bold"), fill="#2b2b2b")
            cv.create_text(cx, cy + r + 20, text=name, font=("Segoe UI", 9, "bold"), fill="#2b2b2b")
            cv.create_text(cx, cy + r + 37, text=until_text(lim["reset"]) if lim and lim["reset"] else "",
                           font=("Segoe UI", 8), fill="#8a8a8a")
        if not u:
            note = "Veri yok: kullanım paneli modu bir yazışmada çalışınca dolar."
        else:
            age = time.time() - u["updated"]
            note = ("Veri " + ago(age) + " güncellendi" + (" (eski olabilir)" if age > 3600 else "") +
                    " · kaynak: kullanım paneli")
        tk.Label(fr, text=note, bg=BUBBLE_BG, fg="#8a8a8a", font=("Segoe UI", 8), wraplength=320,
                 justify="left").pack(anchor="w", padx=12, pady=(0, 8))
        w.bind("<Button-1>", lambda e: self.hide_usage())
        self.usage_win = w
        self.usage_until = time.time() + 12
        w.update_idletasks()
        self.place_popup(w, "usage", 0.3)

    def hide_usage(self):
        if self.usage_win:
            try:
                self.usage_win.destroy()
            except Exception:
                pass
            self.usage_win = None

    def on_enter(self, e):
        self.app.touch()
        if self.tip_hide:
            try:
                self.win.after_cancel(self.tip_hide)
            except Exception:
                pass
            self.tip_hide = None
        if not self.bubble and not self.drag and not self.removing:
            self.show_tip()

    def on_leave(self, e):
        if self.tip:
            self.tip_hide = self.win.after(250, self.hide_tip)

    # ---- hover label
    def show_tip(self):
        import tkinter as tk
        if self.tip:
            return
        self.tip = popup(self.app, "#2b2b2b")
        tk.Label(self.tip, text=self.tip_text(), bg="#2b2b2b", fg="#ffffff", font=("Segoe UI", 9, "bold"),
                 padx=8, pady=3).pack()
        self.tip.update_idletasks()
        self.place_tip()

    def tip_text(self):
        fl = self.flag()
        extra = {"mavi": "  ● okunmadı", "sari": "  ● cevap bekliyor"}.get(fl, "")
        return self.label() + extra

    def place_tip(self):
        self.place_popup(self.tip, "tip", 0.6)

    def hide_tip(self):
        self.tip_hide = None
        if self.tip:
            try:
                self.tip.destroy()
            except Exception:
                pass
            self.tip = None

    # ---- chat line
    def say(self, text, secs):
        import tkinter as tk
        self.hide_speech()
        self.speech = popup(self.app, G3)
        tk.Label(self.speech, text=text, bg=WH, fg="#222222", font=("Segoe UI", 9), padx=7, pady=3).pack(padx=1, pady=1)
        self.speech_text, self.speech_until = text, time.time() + secs
        self.speech.update_idletasks()
        self.place_speech()

    def place_speech(self):
        self.place_popup(self.speech, "speech", 0.55)

    def hide_speech(self):
        if self.speech:
            try:
                self.speech.destroy()
            except Exception:
                pass
            self.speech = None
        self.speech_text = ""

    # ---- click bubble
    def label(self):
        return self.app.label_for(self.sid, self.st)

    def bubble_text(self):
        cat = self.current_cat()
        what = TEXT.get(cat, cat)
        if cat == "uyku":
            what = f"Uyuyor (zzz) - {int((time.time() - self.st.get('zaman', 0)) // 60)} dk boşta"
        if cat == "bekliyor" and self.desk.get("ask"):
            what = "Senden cevap bekliyor: " + self.desk["ask"]
        act = (self.play or {}).get("act") or self.mode
        if act and self.free_time():
            what += " · şimdi: " + dict(MENU).get(act, act).lower() + (" (hep)" if self.mode and not self.play else "")
        tool = self.st.get("arac") or ""
        if tool.startswith("mcp__"):
            tool = tool.split("__")[1] if tool.count("__") >= 2 else tool
        extra = [ago(time.time() - self.st.get("zaman", time.time()))]
        if tool and cat not in ("bosta", "uyku", "kutlama"):
            extra.insert(0, "araç: " + tool)
        return self.label(), what, " · ".join(extra)

    def show_bubble(self, keep=False):
        import tkinter as tk
        self.hide_bubble()
        b = popup(self.app, O)
        fr = tk.Frame(b, bg=BUBBLE_BG)
        fr.pack(padx=2, pady=2)
        t1, t2, t3 = self.bubble_text()
        self.b_labels = [
            tk.Label(fr, text=t1, bg=BUBBLE_BG, fg="#2b2b2b", font=("Segoe UI", 10, "bold"), wraplength=280, justify="left"),
            tk.Label(fr, text=t2, bg=BUBBLE_BG, fg="#b4532f", font=("Segoe UI", 9), wraplength=280, justify="left"),
            tk.Label(fr, text=t3, bg=BUBBLE_BG, fg="#8a8a8a", font=("Segoe UI", 8), justify="left"),
        ]
        for i, l in enumerate(self.b_labels):
            l.pack(anchor="w", padx=10, pady=(8 if i == 0 else 0, 1))
            l.bind("<Button-1>", lambda e: self.hide_bubble())
        row = tk.Frame(fr, bg=BUBBLE_BG)
        row.pack(anchor="w", padx=10, pady=(6, 8))
        style = dict(bg="#f1dfcd", fg="#5a3a2a", activebackground="#e8cdb4", relief="flat", bd=0,
                     font=("Segoe UI", 8), padx=8, pady=3, cursor="hand2")
        tk.Button(row, text="Yazışmayı aç", command=self.open_chat, **style).pack(side="left", padx=(0, 6))
        tk.Button(row, text="Bu Clawd'u kaldır", command=self.dismiss, **style).pack(side="left", padx=(0, 6))
        tk.Button(row, text="Clawd'u tamamen kapat", command=self.app.quit, **style).pack(side="left")
        b.bind("<Enter>", lambda e: setattr(self, "bubble_until", None))
        b.bind("<Leave>", lambda e: setattr(self, "bubble_until", time.time() + 4))
        self.bubble = b
        self.bubble_until = None if keep else time.time() + 10
        b.update_idletasks()
        self.place_bubble()

    def place_bubble(self):
        b = self.bubble
        if self.bubble_until and time.time() > self.bubble_until:
            self.hide_bubble()
            return
        if int(time.time() * 2) % 2 == 0:
            for l, t in zip(self.b_labels, self.bubble_text()):
                if l.cget("text") != t:
                    l.configure(text=t)
        self.place_popup(b, "bubble", 0.3)

    def hide_bubble(self):
        if self.bubble:
            try:
                self.bubble.destroy()
            except Exception:
                pass
            self.bubble = None

    def destroy(self):
        self.hide_bubble(); self.hide_tip(); self.hide_speech(); self.close_menu(); self.hide_usage(); self.hide_memory()
        try:
            self.win.destroy()
        except Exception:
            pass


# ---------------------------------------------------------------- tray icon
# Clawd starts as a small icon in the taskbar's notification area. A left or
# right click opens a menu: show Clawd as a mod (inside the Claude app, above
# the message box), as the desktop pets, or both. The mod reads the choice
# from GORUNUM_DOSYA ("mod": false hides it), so the app and the mod never
# need to talk to each other directly.
GORUNUM_DOSYA = os.path.join(os.path.expanduser("~"), ".claude", "clawd_gorunum.json")
GORUNUMLER = [("mod", "Mod olarak (Claude'da mesaj kutusunun üstünde)"),
              ("masaustu", "Masaüstü uygulaması olarak (görev çubuğunda)"),
              ("ikisi", "İkisi aynı anda")]
TRAY_KURULUM = 7
TRAY_DONATE = 8
TRAY_KAPAT = 9
DONATE_URL = "https://buymeacoffee.com/bykyo"


def icon_path():
    for p in (os.path.join(RES, "launcher", "clawd.ico"), os.path.join(RES, "clawd.ico"),
              os.path.join(os.path.dirname(os.path.abspath(__file__)), "launcher", "clawd.ico")):
        if os.path.exists(p):
            return p
    return None


class Tray:
    """The notification-area icon. It runs its own message loop in a thread;
    a menu pick lands in `self.picks`, which the Tk loop drains every tick."""
    WM_TRAY = 0x8000 + 1          # WM_APP + 1

    def __init__(self, tip="Clawd"):
        import queue, threading
        self.picks = queue.Queue()
        self.view = None              # current choice, read by the menu for its check mark
        self.tip = tip
        self.hwnd = None
        self.ok = threading.Event()
        threading.Thread(target=self._run, daemon=True, name="clawd-tray").start()
        self.ok.wait(3)

    def _api(self):
        import ctypes
        from ctypes import wintypes as wt
        u, s = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("shell32")
        LRESULT = ctypes.c_ssize_t
        self.WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [("style", wt.UINT), ("lpfnWndProc", self.WNDPROC), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", wt.HINSTANCE), ("hIcon", wt.HICON),
                        ("hCursor", wt.HANDLE), ("hbrBackground", wt.HBRUSH), ("lpszMenuName", wt.LPCWSTR),
                        ("lpszClassName", wt.LPCWSTR)]

        class NID(ctypes.Structure):
            _fields_ = [("cbSize", wt.DWORD), ("hWnd", wt.HWND), ("uID", wt.UINT), ("uFlags", wt.UINT),
                        ("uCallbackMessage", wt.UINT), ("hIcon", wt.HICON), ("szTip", wt.WCHAR * 128),
                        ("dwState", wt.DWORD), ("dwStateMask", wt.DWORD), ("szInfo", wt.WCHAR * 256),
                        ("uVersion", wt.UINT), ("szInfoTitle", wt.WCHAR * 64), ("dwInfoFlags", wt.DWORD),
                        ("guidItem", ctypes.c_byte * 16), ("hBalloonIcon", wt.HICON)]

        u.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]; u.DefWindowProcW.restype = LRESULT
        u.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]; u.RegisterClassW.restype = wt.ATOM
        u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD, ctypes.c_int, ctypes.c_int,
                                      ctypes.c_int, ctypes.c_int, wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID]
        u.CreateWindowExW.restype = wt.HWND
        u.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]
        u.LoadImageW.restype = wt.HANDLE
        u.LoadIconW.argtypes = [wt.HINSTANCE, wt.LPVOID]; u.LoadIconW.restype = wt.HICON
        u.CreatePopupMenu.restype = wt.HMENU
        u.AppendMenuW.argtypes = [wt.HMENU, wt.UINT, ctypes.c_size_t, wt.LPCWSTR]
        u.TrackPopupMenu.argtypes = [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.LPVOID]
        u.TrackPopupMenu.restype = ctypes.c_int
        u.DestroyMenu.argtypes = [wt.HMENU]
        u.SetForegroundWindow.argtypes = [wt.HWND]
        u.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        u.GetCursorPos.argtypes = [ctypes.POINTER(wt.POINT)]
        u.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), wt.HWND, wt.UINT, wt.UINT]
        u.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
        u.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]; u.DispatchMessageW.restype = LRESULT
        u.RegisterWindowMessageW.argtypes = [wt.LPCWSTR]; u.RegisterWindowMessageW.restype = wt.UINT
        u.DestroyWindow.argtypes = [wt.HWND]
        s.Shell_NotifyIconW.argtypes = [wt.DWORD, ctypes.POINTER(NID)]; s.Shell_NotifyIconW.restype = wt.BOOL
        return ctypes, wt, u, s, WNDCLASSW, NID

    def _run(self):
        try:
            ctypes, wt, u, s, WNDCLASSW, NID = self._api()
            self._u, self._s = u, s
            created = u.RegisterWindowMessageW("TaskbarCreated")

            def proc(hwnd, msg, wp, lp):
                try:
                    if msg == self.WM_TRAY and lp in (0x0202, 0x0205):      # left / right button up
                        self._menu(hwnd)
                        return 0
                    if msg == created:                                        # Explorer restarted
                        self._add(NIM=0)
                        return 0
                    if msg == 0x0010:                                         # WM_CLOSE
                        self._add(NIM=2)
                        u.DestroyWindow(hwnd)
                        return 0
                    if msg == 0x0002:                                         # WM_DESTROY
                        ctypes.windll.user32.PostQuitMessage(0)
                        return 0
                except Exception as ex:
                    log("tray proc", repr(ex))
                return u.DefWindowProcW(hwnd, msg, wp, lp)

            self._proc = self.WNDPROC(proc)                                   # kept alive
            wc = WNDCLASSW()
            wc.lpfnWndProc = self._proc
            wc.lpszClassName = "ClawdTray"
            u.RegisterClassW(ctypes.byref(wc))
            self.hwnd = u.CreateWindowExW(0, "ClawdTray", "Clawd", 0, 0, 0, 0, 0, None, None, None, None)
            small = ctypes.windll.user32.GetSystemMetrics(49) or 16          # SM_CXSMICON
            ico = icon_path()
            self.hicon = u.LoadImageW(None, ico, 1, small, small, 0x10) if ico else None   # IMAGE_ICON, LR_LOADFROMFILE
            if not self.hicon:
                self.hicon = u.LoadIconW(None, ctypes.c_void_p(32512))       # IDI_APPLICATION
            self._NID = NID
            log("tepsi simgesi", "eklendi" if self._add(NIM=0) else "eklenemedi", "ikon:", bool(ico))
        except Exception as ex:
            log("tray", repr(ex))
            self.ok.set()
            return
        self.ok.set()
        msg = wt.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            u.TranslateMessage(ctypes.byref(msg))
            u.DispatchMessageW(ctypes.byref(msg))

    def _add(self, NIM):
        import ctypes
        nid = self._NID()
        nid.cbSize = ctypes.sizeof(self._NID)
        nid.hWnd, nid.uID = self.hwnd, 1
        nid.uFlags = 0x1 | 0x2 | 0x4                                         # MESSAGE | ICON | TIP
        nid.uCallbackMessage = self.WM_TRAY
        nid.hIcon = self.hicon
        nid.szTip = self.tip[:127]
        return self._s.Shell_NotifyIconW(NIM, ctypes.byref(nid))           # 0 add, 2 delete

    def _menu(self, hwnd):
        import ctypes
        from ctypes import wintypes as wt
        u = self._u
        m = u.CreatePopupMenu()
        u.AppendMenuW(m, 0x1 | 0x2, 0, "Clawd Desktop v1 · Nasıl açılsın?") # MF_GRAYED | MF_DISABLED
        u.AppendMenuW(m, 0x800, 0, None)                                     # MF_SEPARATOR
        for i, (key, text) in enumerate(GORUNUMLER, 1):
            u.AppendMenuW(m, 0x8 if self.view == key else 0, i, text)       # MF_CHECKED
        u.AppendMenuW(m, 0x800, 0, None)
        u.AppendMenuW(m, 0, TRAY_KURULUM, "Kurulum / Ayarlar")
        u.AppendMenuW(m, 0, TRAY_DONATE, "☕ Destek Ol (Buy Me a Coffee)")
        u.AppendMenuW(m, 0x800, 0, None)
        u.AppendMenuW(m, 0, TRAY_KAPAT, "Clawd'u kapat")
        pt = wt.POINT()
        u.GetCursorPos(ctypes.byref(pt))
        u.SetForegroundWindow(hwnd)                                          # so the menu closes on an outside click
        cmd = u.TrackPopupMenu(m, 0x0100 | 0x0002 | 0x0020, pt.x, pt.y, 0, hwnd, None)   # RETURNCMD | RIGHTBUTTON | BOTTOMALIGN
        u.PostMessageW(hwnd, 0, 0, 0)
        u.DestroyMenu(m)
        if cmd:
            if 1 <= cmd <= len(GORUNUMLER):
                self.picks.put(GORUNUMLER[cmd - 1][0])
            elif cmd == TRAY_KURULUM:
                self.picks.put("kurulum")
            elif cmd == TRAY_DONATE:
                self.picks.put("donate")
            else:
                self.picks.put("kapat")

    def set_tip(self, tip):
        self.tip = tip
        if self.hwnd:
            try:
                self._add(NIM=1)                                             # NIM_MODIFY
            except Exception:
                pass

    def stop(self):
        if self.hwnd:
            try:
                self._add(NIM=2)                                             # remove now, not at thread exit
                self._u.PostMessageW(self.hwnd, 0x0010, 0, 0)
            except Exception:
                pass
            self.hwnd = None


def write_view(view):
    """The mod's half of the choice: ~/.claude/clawd_gorunum.json."""
    try:
        os.makedirs(os.path.dirname(GORUNUM_DOSYA), exist_ok=True)
        tmp = GORUNUM_DOSYA + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"gorunum": view, "mod": view in ("mod", "ikisi"), "masaustu": view in ("masaustu", "ikisi"),
                       "zaman": int(time.time())}, f, ensure_ascii=False)
        os.replace(tmp, GORUNUM_DOSYA)
    except Exception as ex:
        log("gorunum", repr(ex))


class App:
    def __init__(self, durum, snapshot=False, server=None, view=None):
        import tkinter as tk
        self.durum, self.snapshot, self.server = durum, snapshot, server
        # How Clawd shows: None until picked from the tray menu at every start
        # (the snapshot check always draws the desktop pets).
        self.view = "masaustu" if snapshot else view
        self.tray = None
        self.root = tk.Tk()
        self.root.withdraw()
        dpi = self.root.winfo_fpixels("1i")
        self.scale = max(3, min(8, round(4 * dpi / 96)))
        self.area = work_area() if not snapshot else (0, 0, 1000, 260)
        self.ox = -30000 if snapshot else 0       # snapshot windows live far off screen
        self.clawds = {}
        self.seen = {}
        self.dismissed = set()
        self._frames, self._imgs = {}, {}
        self.titles_cache, self.titles, self.prompts = {}, {}, {}
        self._anchors = {}
        self._grids = {}
        self._by_look = {}
        self.settings = load_json(AYAR, {}) if not snapshot else {"ses": False}
        self.settings.setdefault("ses", True); self.settings.setdefault("uyarilar", {})
        self.rules = load_rules()
        self.groups_cache, self.groups = {}, {}
        self._acc_cache = {}
        self.usage, self.sweat = (None, 0)
        self.last_touch = time.time()
        self.last_sound = 0.0
        if not snapshot:
            make_sounds()
        self.modes = {}
        if not snapshot:
            try:
                with open(MODES, "r", encoding="utf-8") as f:
                    self.modes = json.load(f)
            except Exception:
                pass
        self.tick_n = 0
        self.last_refresh = 0.0
        now = time.time()
        self.next_chat = now + random.uniform(*CHAT_EVERY)
        self.next_cat = now + random.uniform(*CAT_EVERY)

    # ---- sprites
    def frames(self, name):
        if name not in self._frames:
            self._frames[name] = ANIMS[name]()
        return self._frames[name]

    def compose(self, name, i, flip, acc=(), sweat=0):
        """The frame as shown: mirrored if needed, with accessories and sweat."""
        k = (name, i, flip, acc, sweat)
        g = self._grids.get(k)
        if g is None:
            src = self.frames(name)[i]
            g = src.flipped() if flip else Grid()
            if not flip:
                g.p = [list(r) for r in src.p]
            if acc or sweat:
                draw_accessories(g, acc, i, flip, sweat, name)
            self._grids[k] = g
        return g

    def image(self, name, i, flip, acc=(), sweat=0):
        """Frames that look the same share one image, so switching to an
        identical frame costs no redraw at all."""
        import tkinter as tk
        k = (name, i, flip, acc, sweat)
        if k not in self._imgs:
            if len(self._imgs) > 1500:         # keep memory bounded
                self._imgs.clear(); self._grids.clear(); self._by_look.clear()
            g = self.compose(name, i, flip, acc, sweat)
            data = " ".join("{" + " ".join(c or KEY for c in row) + "}" for row in g.p)
            im = self._by_look.get(data)
            if im is None:
                im = tk.PhotoImage(width=W, height=H)
                im.put(data)
                im = self._by_look[data] = im.zoom(self.scale)
            self._imgs[k] = im
        return self._imgs[k]

    def touch(self):
        self.last_touch = time.time()

    def track_window(self, w):
        if not hasattr(self, "_windows"):
            self._windows = []
        self._windows = [x for x in self._windows if x.winfo_exists()] + [w]
        if getattr(self, "hidden_from_capture", False):
            self.root.after(50, lambda: set_capture_hidden(w, True))

    def check_sharing(self):
        mode = self.settings.get("paylasim_gizle", "oto")
        why = ""
        if mode == "hep":
            why = "hep gizli"
        elif mode == "oto":
            try:
                found = [SHARE_APPS[n] for n in running_processes() if n in SHARE_APPS]
                why = found[0] if found else ""
            except Exception:
                why = ""
        hide = bool(why)
        if hide != getattr(self, "hidden_from_capture", False):
            self.hidden_from_capture = hide
            for w in [x for x in getattr(self, "_windows", []) if x.winfo_exists()]:
                set_capture_hidden(w, hide)
            log("paylaşımda gizleme", "açık: " + why if hide else "kapalı")

    def cycle_sharing(self):
        order = ["oto", "hep", "kapali"]
        cur = self.settings.get("paylasim_gizle", "oto")
        self.settings["paylasim_gizle"] = order[(order.index(cur) + 1) % 3 if cur in order else 0]
        save_json(AYAR, self.settings)
        self.hidden_from_capture = None
        self.check_sharing()

    def memory_frames(self):
        """The remembering film as PhotoImages (ani/kare_*.png), loaded once."""
        import tkinter as tk
        if getattr(self, "_memory", None) is None:
            make_cloud_frames()
            files = sorted(glob.glob(os.path.join(HERE, "ani", "bulut_*.png"))) or \
                sorted(glob.glob(os.path.join(RES, "ani", "bulut_*.png")))
            try:
                self._memory = [tk.PhotoImage(file=f) for f in files]
            except Exception as ex:
                log("ani", repr(ex))
                self._memory = []
        return self._memory

    def sound(self, name, wait=False):
        if self.snapshot or not self.settings.get("ses", True):
            return
        if not wait and time.time() - self.last_sound < 0.35:
            return
        self.last_sound = time.time()
        play_sound(name, wait)

    def toggle_sound(self):
        self.settings["ses"] = not self.settings.get("ses", True)
        save_json(AYAR, self.settings)
        if self.settings["ses"]:
            self.sound("dogum")

    def night(self):
        h = time.localtime().tm_hour
        return NIGHT[0] <= h < NIGHT[1]

    def moods(self):
        """Yesterday's log decides today's badge: many errors -> plaster, a clean busy day -> medal."""
        today = time.strftime("%Y-%m-%d")
        if getattr(self, "_mood_day", None) != today:
            self._mood_day = today
            y = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
            out = {}
            for sid, mins in karne_data_dir(y, GUNLUK_DIR).items():
                work = sum(v for k, v in mins.items() if k not in ("onay", "hata"))
                errors = mins.get("_hata_sayisi", 0)
                if errors >= 3:
                    out[sid] = "bandaj"
                elif work >= 30 and errors == 0:
                    out[sid] = "madalya"
            self._moods = out
        return self._moods

    def accessories_for(self, sid, st):
        info = self.titles.get(sid) or {}
        key = (info.get("title", ""), self.groups.get(info.get("local", ""), ""), st.get("cwd", ""), st.get("etiket", ""))
        if key not in self._acc_cache:
            self._acc_cache[key] = pick_accessories(self.rules, key[1], key[0] or key[3], key[2])
        acc = dict(self._acc_cache[key])
        if self.night():
            acc["kafa"] = "gece-takkesi"
        mood = self.moods().get(sid)
        if mood:
            acc["rozet"] = mood
        return tuple(sorted(acc.items()))

    def karne_path(self, day):
        os.makedirs(KARNE_DIR, exist_ok=True)
        return os.path.join(KARNE_DIR, f"karne_{day}.png")

    def build_karne(self, day=None):
        day = day or time.strftime("%Y-%m-%d")
        out = self.karne_path(day)
        text = make_karne(day, out, self.titles, self.rules, self.groups)
        return out, text

    def open_karne(self):
        try:
            out, _ = self.build_karne()
            os.startfile(out)
        except Exception as ex:
            log("karne", repr(ex))

    def mark_open_day(self):
        days = load_json(os.path.join(HERE, "acik_gunler.json"), [])
        today = time.strftime("%Y-%m-%d")
        if today not in days:
            days = (days + [today])[-60:]
            save_json(os.path.join(HERE, "acik_gunler.json"), days)

    def check_karne(self):
        lt = time.localtime()
        today = time.strftime("%Y-%m-%d", lt)
        if (lt.tm_hour, lt.tm_min) >= KARNE_SAAT and self.settings.get("karne") != today \
                and self.settings.get("karne_telegram", True):
            self.settings["karne"] = today
            save_json(AYAR, self.settings)
            try:
                out, text = self.build_karne(today)
                send_telegram(out, text, dry=os.environ.get("CLAWD_TG_DENE") == "1")
            except Exception as ex:
                log("karne", repr(ex))

    def send_alert(self, c, fl):
        os.makedirs(UYARI_DIR, exist_ok=True)
        png = os.path.join(UYARI_DIR, f"{c.sid[:8]}.png")
        title = c.label()
        if fl == "sari":
            line = "İşlem yapmanız gerekiyor" + (": " + c.desk["ask"] if c.desk.get("ask") else ".")
            text = f'⚠️ "{title}" yazışmasında işlem yapmanız gerekiyor.' + (f"\nSoru: {c.desk['ask']}" if c.desk.get("ask") else "")
        else:
            line = "Bitti, sonucuna henüz bakmadınız."
            text = f'✅ "{title}" yazışması bitti, sonucuna henüz bakmadınız.'
        text += "\n(Clawd 10 dakikadır seni bekliyor. Çift tıklarsan yazışma açılır.)"
        g = self.compose(*c.last_frame, c.acc, 0)
        clawd_card(g, title, line, png, fl)
        send_telegram(png, text, dry=os.environ.get("CLAWD_TG_DENE") == "1")

    def check_alerts(self):
        now = time.time()
        sent = self.settings.setdefault("uyarilar", {})
        changed = False
        for c in self.clawds.values():
            fl = c.flag() if c.alive() and not c.spawning else None
            cat = c.current_cat()
            if c.flag_prev == "init":
                c.flag_prev, c.flag_since, c.prev_cat = fl, now, cat
                continue
            if fl != c.flag_prev:
                if fl:
                    self.sound("bitti" if fl == "mavi" else "onay")
                c.flag_prev, c.flag_since = fl, now
            if cat == "kutlama" and c.prev_cat != "kutlama":
                self.sound("bitti")
            c.prev_cat = cat
            if fl and now - c.flag_since >= ALERT_AFTER:
                key = f"{c.sid}|{fl}|{int(c.st.get('zaman', 0))}"
                if key not in sent:
                    sent[key] = now
                    changed = True
                    self.send_alert(c, fl)
        if changed:
            for k in [k for k, t in sent.items() if now - t > 7 * 86400]:
                del sent[k]
            save_json(AYAR, self.settings)

    def ground(self):
        return self.area[3] - H * self.scale

    def anchor(self, name, i, flip):
        k = (name, i, flip)
        if k not in self._anchors:
            cx, top = body_anchor(self.frames(name)[i % len(self.frames(name))])
            self._anchors[k] = (W - cx if flip else cx, top)
        return self._anchors[k]

    def save_modes(self):
        self.modes = {c.sid: c.mode for c in self.clawds.values() if c.mode}
        if self.snapshot:
            return
        try:
            with open(MODES, "w", encoding="utf-8") as f:
                json.dump(self.modes, f)
        except Exception:
            pass

    def nearest_idle(self, me):
        cands = [c for c in self.clawds.values() if c is not me and c.is_idle()]
        cands.sort(key=lambda c: abs(c.x - me.x))
        return cands[0] if cands and abs(cands[0].x - me.x) < 1200 else None

    def free_x(self, left, right):
        best, bestd = left, -1
        for _ in range(25):
            x = random.uniform(left, max(left, right))
            d = min([abs(x - c.x) for c in self.clawds.values()] or [1e9])
            if d > bestd:
                best, bestd = x, d
            if d > W * self.scale * 1.3:
                break
        return best

    # ---- labels
    def label_for(self, sid, st):
        t = self.titles.get(sid)
        if t and t["title"]:
            return t["title"]
        folder = os.path.basename((st.get("cwd") or "").rstrip("\\/")) or "yazışma"
        words = st.get("etiket") or ""
        if not words and st.get("transcript"):
            if sid not in self.prompts:
                self.prompts[sid] = first_prompt(st["transcript"])
            words = self.prompts[sid]
        return f"{folder} · {words}" if words else folder

    # ---- state folder
    def poll(self):
        if self.tick_n % (POLL_TICKS * 10) == 1 and not self.snapshot:
            self.titles = desktop_titles(self.titles_cache)       # only changed files are re-read
            self.groups = desktop_groups(self.groups_cache)
        if self.tick_n % (POLL_TICKS * 60) == 1 and not self.snapshot:
            self.usage = read_usage()
            self.sweat = sweat_level(self.usage)
        if self.tick_n % (POLL_TICKS * 40) == 1 and not self.snapshot:
            self.area = work_area()
        if not self.desktop_on():                 # mod only, or nothing picked yet: no desktop pets
            for sid in list(self.clawds):
                self.remove(sid)
            return
        now = time.time()
        found = set()
        try:
            names = [n for n in os.listdir(self.durum) if n.endswith(".json")]
        except Exception:
            names = []
        for n in names:
            sid = n[:-5]
            p = os.path.join(self.durum, n)
            try:
                m = os.path.getmtime(p)
            except Exception:
                continue
            if self.seen.get(sid, (None,))[0] != m:
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        st = json.load(f)
                except Exception:
                    continue
                self.seen[sid] = (m, st)
            st = self.seen[sid][1]
            info = self.titles.get(sid) or {}
            archived = info.get("archived", False)
            alive = (st.get("kategori") != "cikis" and not archived and sid not in self.dismissed
                     and (self.snapshot or now - st.get("zaman", 0) < MAX_IDLE))
            if alive:
                found.add(sid)
            c = self.clawds.get(sid)
            if c:
                if sid in self.titles:
                    c.desk = info
                c.acc = self.accessories_for(sid, st)
                if alive:
                    c.update_state(st)
                elif not c.removing:
                    c.leave()
            elif alive:
                self.clawds[sid] = Clawd(self, sid, st)
                self.clawds[sid].desk = info
                self.clawds[sid].mode = self.modes.get(sid)
                self.clawds[sid].acc = self.accessories_for(sid, st)
                self.sound("dogum")
        for sid, c in self.clawds.items():
            if sid not in found and not c.removing:
                c.leave()

    # ---- rare social moments
    def drop_riders(self, base):
        for o in self.clawds.values():
            if o.base is base:
                o.unstack()

    def start_chat(self, a, b):
        lines = random.choice(DIALOGS)
        for role, (c, p) in enumerate(((a, b), (b, a))):
            c.social = {"type": "chat", "partner": p, "phase": "approach", "role": role, "lines": lines}
            c.wander = 0

    def social_check(self):
        now = time.time()
        if now >= self.next_chat:
            idle = [c for c in self.clawds.values() if c.is_idle()]
            pairs = sorted(((abs(a.x - b.x), a, b) for i, a in enumerate(idle) for b in idle[i + 1:]), key=lambda t: t[0])
            pairs = [p for p in pairs if p[0] < 900]
            if pairs:
                self.start_chat(pairs[0][1], pairs[0][2])
                self.next_chat = now + random.uniform(*CHAT_EVERY)
            else:
                self.next_chat = now + 60
        if now >= self.next_cat:
            idle = [c for c in self.clawds.values() if c.is_idle()]
            if idle:
                random.choice(idle).social = {"type": "kedi"}
                self.next_cat = now + random.uniform(*CAT_EVERY)
            else:
                self.next_cat = now + 120

    def remove(self, sid):
        c = self.clawds.pop(sid)
        self.drop_riders(c)
        if c.social:
            c.end_social()
        c.destroy()

    def tick(self):
        self.tick_n += 1
        try:
            if self.tray:
                self.check_tray()
                if not self.root:
                    return
            if self.tick_n % POLL_TICKS == 1:
                self.poll()
            if self.tick_n % FPS == 0:
                self.social_check()
                if not self.snapshot:
                    self.check_alerts()
                    if self.desktop_on() and time.time() - self.last_touch > IDLE_QUIT:
                        log("1 saattir dokunulmadı, kapanıyor")
                        self.quit()
                        return
            if self.tick_n % (FPS * 60) == 0 and not self.snapshot:
                self.check_karne()
                self.mark_open_day()
            if self.tick_n % (FPS * 5) == 3 and not self.snapshot:
                self.check_sharing()
            for sid in list(self.clawds):
                try:
                    alive = self.clawds[sid].tick()
                except Exception as ex:          # one broken Clawd must not stop the others
                    log("clawd error", sid[:8], repr(ex))
                    alive = True
                if not alive:
                    self.remove(sid)
            if self.tick_n % 30 == 0:
                for c in self.clawds.values():
                    for w in (c.win, c.bubble, c.tip, c.speech, c.usage_win, c.memory):
                        if w:
                            w.attributes("-topmost", True)
        except Exception as ex:
            log("tick error", repr(ex))
        if self.server:
            try:
                self.check_server()      # always answer Clawd.exe / --status, whatever broke above
            except Exception as ex:
                log("server error", repr(ex))
        if self.root:
            self.root.after(1000 // FPS, self.tick)

    def check_server(self):
        for _ in range(50):          # drain a click storm in one go
            try:
                conn, _ = self.server.accept()
            except (BlockingIOError, OSError):
                return
            try:
                conn.settimeout(0.5)
                msg = conn.recv(256)
            except Exception:
                msg = b""
            if msg.startswith(b"status"):
                rows = [{"sid": c.sid, "anim": c.anim, "kategori": c.current_cat(), "x": int(c.x), "y": int(c.y),
                         "ustunde": c.base.sid if c.base else None, "sosyal": (c.social or {}).get("type"),
                         "nokta": c.flag(), "mod": c.mode, "oyun": (c.play or {}).get("act"),
                         "aksesuar": dict(c.acc), "terleme": self.sweat, "yerel": c.desk.get("local"), "ani_balonu": c.memory is not None,
                         "kafa_y": int(c.head()[1]), "etiket": c.label(), "hwnd": c.cv.winfo_id()} for c in self.clawds.values()]
                try:
                    conn.sendall(json.dumps({"gorunum": self.view, "tepsi": bool(self.tray and self.tray.hwnd),
                                             "scale": self.scale, "area": self.area, "kaldirilan": sorted(self.dismissed),
                                             "dokunulmadan_sn": int(time.time() - self.last_touch), "ses": self.settings.get("ses"),
                                             "paylasimda_gizli": bool(getattr(self, "hidden_from_capture", False)),
                                             "yenileme": self.last_refresh, "clawds": rows}, ensure_ascii=False).encode("utf-8"))
                except Exception:
                    pass
            try:
                conn.close()
            except Exception:
                pass
            if msg.startswith(b"quit"):
                self.quit()
                return
            if msg.startswith(b"gorunum "):        # same as a tray menu pick (tests, scripts)
                self.choose(msg[8:].decode("utf-8", "replace").strip())
            if msg.startswith(b"refresh"):
                self.refresh()
            if msg.startswith(b"test "):          # used by test_canli.py
                self.test_command(msg[5:].decode("utf-8", "replace").split())

    def test_command(self, words):
        cs = {c.sid: c for c in self.clawds.values()}
        pick = lambda pre: next((c for s, c in cs.items() if s.startswith(pre)), None)
        if words[0] == "sohbet" and len(words) == 3 and pick(words[1]) and pick(words[2]):
            self.start_chat(pick(words[1]), pick(words[2]))
        elif words[0] == "kedi" and pick(words[1]):
            pick(words[1]).social = {"type": "kedi"}
        elif words[0] == "kaldir" and pick(words[1]):
            pick(words[1]).dismiss()
        elif words[0] == "mod" and pick(words[1]):
            pick(words[1]).set_mode(None if words[2] == "yok" else words[2])
        elif words[0] == "nokta" and pick(words[1]):
            pick(words[1]).desk = {"mavi": {"unread": True, "ask": ""}, "sari": {"unread": True, "ask": "Test sorusu?"},
                                   "yok": {}}[words[2]]
        elif words[0] == "uyar" and pick(words[1]):
            c = pick(words[1]); self.send_alert(c, c.flag() or "mavi")
        elif words[0] == "karne":
            out, text = self.build_karne(words[1] if len(words) > 1 else None)
            log("karne", out)
        elif words[0] == "dokunma":
            self.last_touch = time.time() - float(words[1])
        elif words[0] == "hatirla" and pick(words[1]):
            c = pick(words[1]); c.st = dict(c.st, kategori="hatirla"); c.set_shown("hatirla")
        elif words[0] == "paylasim":
            self.settings["paylasim_gizle"] = words[1]; self.hidden_from_capture = None; self.check_sharing()
        elif words[0] == "terle":
            self.sweat = int(words[1])
        elif words[0] == "ac" and pick(words[1]):
            pick(words[1]).open_chat()
        elif words[0] == "oyna" and pick(words[1]):
            pick(words[1]).do_once(words[2])
        elif words[0] == "ust" and pick(words[1]) and pick(words[2]):
            a, b = pick(words[1]), pick(words[2])
            hx, hy = b.head()
            a.x, a.y = hx - a.w / 2 + 4 * self.scale, hy - a.h - 20 * self.scale
            a.try_stack()
            a.vy = 0.01

    # ---- tray menu: how Clawd shows
    def desktop_on(self):
        return self.snapshot or self.view in ("masaustu", "ikisi")

    def check_tray(self):
        import queue
        while True:
            try:
                pick = self.tray.picks.get_nowait()
            except queue.Empty:
                return
            if pick == "kapat":
                self.quit()
                return
            if pick == "donate":
                import webbrowser
                webbrowser.open(DONATE_URL)
                continue
            if pick == "kurulum":
                import subprocess
                if FROZEN:
                    subprocess.Popen([sys.executable, "--kurulum"], creationflags=0x08000000)
                else:
                    subprocess.Popen([sys.executable, "-c", f"import sys;sys.path.insert(0,{HERE!r});import kurulum;kurulum.run({HERE!r},{RES!r})"],
                                     creationflags=0x08000000)
                continue
            self.choose(pick)

    def choose(self, view):
        if view not in dict(GORUNUMLER):
            return
        was_on = self.desktop_on()
        self.view = view
        self.settings["gorunum"] = view
        save_json(AYAR, self.settings)
        write_view(view)
        if self.tray:
            self.tray.view = view
            self.tray.set_tip("Clawd · " + {"mod": "mod", "masaustu": "masaüstü", "ikisi": "mod + masaüstü"}[view])
        self.touch()
        log("görünüm", view)
        if self.desktop_on() and not was_on:
            self.seen.clear()
            self.poll()
        elif not self.desktop_on():
            self.poll()                          # takes the desktop pets away
        text = {"mod": "Clawd artık mod: Claude'da mesaj kutusunun üstünde",
                "masaustu": "Clawd masaüstünde",
                "ikisi": "Clawd hem modda hem masaüstünde"}[view]
        if self.desktop_on():
            text += f" · {len(self.clawds)} yazışma"
        self.toast(text)

    def refresh(self):
        """Clawd.bat while running: every Clawd (also removed ones) comes back."""
        now = time.time()
        if now - self.last_refresh < 3:
            return
        if not self.desktop_on():
            self.last_refresh = now
            self.toast("Clawd sağ altta: simgesine tıklayıp nasıl açılacağını seç")
            return
        self.last_refresh = now
        for c in list(self.clawds.values()):
            c.destroy()
        self.clawds.clear(); self.dismissed.clear(); self.seen.clear(); self.prompts.clear(); self._anchors.clear()
        self.titles_cache = {}
        self.titles = desktop_titles(self.titles_cache)
        self.groups = desktop_groups(self.groups_cache)
        self.rules, self._acc_cache = load_rules(), {}
        self.usage = read_usage(); self.sweat = sweat_level(self.usage)
        self.area = work_area()
        self.touch()
        self.poll()
        self.toast(f"Clawd yenilendi · {len(self.clawds)} yazışma")

    def toast(self, text):
        import tkinter as tk
        t = popup(self, O)
        tk.Label(t, text=text, bg=BUBBLE_BG, fg="#b4532f", font=("Segoe UI", 10, "bold"),
                 padx=12, pady=8).pack(padx=2, pady=2)
        t.update_idletasks()
        t.geometry(f"+{self.area[2] - t.winfo_reqwidth() - 16 + self.ox}+{self.area[3] - t.winfo_reqheight() - 16}")
        self.root.after(3500, t.destroy)

    def quit(self):
        if self.tray:
            self.tray.stop()
        if self.root:
            for c in self.clawds.values():
                c.win.withdraw()
            try:
                self.root.update()
            except Exception:
                pass
            self.sound("kapat", wait=True)
        for c in self.clawds.values():
            c.destroy()
        self.clawds = {}
        try:
            self.root.destroy()
        except Exception:
            pass
        self.root = None

    def run(self):
        self.mark_open_day()
        self.titles = desktop_titles(self.titles_cache)
        self.groups = desktop_groups(self.groups_cache)
        self.usage = read_usage(); self.sweat = sweat_level(self.usage)
        self.tray = Tray("Clawd · nasıl açılsın? Tıkla")
        if self.view:                            # started with --gorunum: no question
            self.choose(self.view)
        else:
            self.tray.view = self.settings.get("gorunum")     # last choice gets the check mark
            self.toast("Clawd sağ altta: simgesine tıklayıp nasıl açılacağını seç")
        self.root.after(1000 // FPS, self.tick)
        self.root.mainloop()


# ---------------------------------------------------------------- snapshot
# Screen capture is black on this machine (even PrintWindow), so the check
# mode draws without the screen: Clawds from the very frames their windows
# show, the popups by Windows GDI into memory with the same font, colours,
# texts and anchor points as the real popups.
def gdi_box(lines, bg, border, bw=2, padx=10, pady=8, buttons=(), max_w=280):
    """lines: [(text, pt, bold, '#rrggbb')]. Returns (w, h, rows of RGB)."""
    import ctypes
    from ctypes import wintypes
    u, gd = ctypes.windll.user32, ctypes.windll.gdi32
    vp = ctypes.c_void_p
    gd.CreateCompatibleDC.restype = vp; gd.CreateCompatibleDC.argtypes = [vp]
    gd.CreateFontW.restype = vp
    gd.CreateFontW.argtypes = [ctypes.c_int] * 5 + [ctypes.c_uint] * 8 + [ctypes.c_wchar_p]
    gd.SelectObject.restype = vp; gd.SelectObject.argtypes = [vp, vp]
    gd.CreateDIBSection.restype = vp
    gd.CreateDIBSection.argtypes = [vp, vp, ctypes.c_uint, ctypes.POINTER(vp), vp, ctypes.c_uint]
    gd.SetTextColor.argtypes = [vp, ctypes.c_uint]; gd.SetBkMode.argtypes = [vp, ctypes.c_int]
    gd.DeleteObject.argtypes = [vp]; gd.DeleteDC.argtypes = [vp]
    u.DrawTextW.argtypes = [vp, ctypes.c_wchar_p, ctypes.c_int, ctypes.POINTER(wintypes.RECT), ctypes.c_uint]
    DT_WORDBREAK, DT_CALCRECT, DT_NOPREFIX = 0x10, 0x400, 0x800
    dc = gd.CreateCompatibleDC(None)
    allt = list(lines) + [(t, 8, False, "#5a3a2a") for t in buttons]
    fonts = [gd.CreateFontW(-round(pt * 96 / 72), 0, 0, 0, 700 if b else 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")
             for _, pt, b, _ in allt]

    def measure(t, f):
        gd.SelectObject(dc, f)
        r = wintypes.RECT(0, 0, max_w, 0)
        u.DrawTextW(dc, t, -1, ctypes.byref(r), DT_WORDBREAK | DT_CALCRECT | DT_NOPREFIX)
        return r.right, r.bottom
    boxes = [measure(t, f) for (t, _, _, _), f in zip(allt, fonts)]
    nl = len(lines)
    bpx, bpy, gap = 8, 3, 6
    btn_w = sum(b[0] + 2 * bpx for b in boxes[nl:]) + gap * max(0, len(buttons) - 1)
    btn_h = (max(b[1] for b in boxes[nl:]) + 2 * bpy + 6) if buttons else 0
    w = max([b[0] for b in boxes[:nl]] + [btn_w]) + 2 * (padx + bw)
    h = sum(b[1] for b in boxes[:nl]) + (nl - 1) + btn_h + 2 * (pady + bw)

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32), ("biHeight", ctypes.c_int32),
                    ("biPlanes", ctypes.c_uint16), ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("a", ctypes.c_int32), ("b", ctypes.c_int32),
                    ("c", ctypes.c_uint32), ("d", ctypes.c_uint32)]
    bits = vp()
    bmp = gd.CreateDIBSection(dc, ctypes.byref(BIH(40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0)), 0, ctypes.byref(bits), None, 0)
    old = gd.SelectObject(dc, bmp)
    buf = (ctypes.c_uint8 * (w * h * 4)).from_address(bits.value)

    def fill(x0, y0, x1, y1, col):
        r_, g_, b_ = hex_rgb(col)
        for y in range(max(0, y0), min(h, y1)):
            for x in range(max(0, x0), min(w, x1)):
                i = (y * w + x) * 4
                buf[i], buf[i + 1], buf[i + 2] = b_, g_, r_
    fill(0, 0, w, h, border)
    fill(bw, bw, w - bw, h - bw, bg)
    gd.SetBkMode(dc, 1)

    def text(t, f, col, x0, y0, x1, y1):
        gd.SelectObject(dc, f)
        r_, g_, b_ = hex_rgb(col)
        gd.SetTextColor(dc, r_ | (g_ << 8) | (b_ << 16))
        rc = wintypes.RECT(x0, y0, x1, y1)
        u.DrawTextW(dc, t, -1, ctypes.byref(rc), DT_WORDBREAK | DT_NOPREFIX)
    y = bw + pady
    for (t, _, _, col), f, (tw, th) in zip(lines, fonts, boxes):
        text(t, f, col, bw + padx, y, bw + padx + max_w, y + th)
        y += th + 1
    if buttons:
        y += 6
        x = bw + padx
        for (t, _, _, col), f, (tw, th) in zip(allt[nl:], fonts[nl:], boxes[nl:]):
            fill(x, y, x + tw + 2 * bpx, y + th + 2 * bpy, "#f1dfcd")
            text(t, f, col, x + bpx, y + bpy, x + bpx + tw + 2, y + bpy + th)
            x += tw + 2 * bpx + gap
    raw = bytes(buf)
    gd.SelectObject(dc, old); gd.DeleteObject(bmp)
    for f in fonts:
        gd.DeleteObject(f)
    gd.DeleteDC(dc)
    rows = [[(raw[(y * w + x) * 4 + 2], raw[(y * w + x) * 4 + 1], raw[(y * w + x) * 4]) for x in range(w)] for y in range(h)]
    return w, h, rows


def snapshot(out, durum, demo=None, ticks=12):
    """Runs the real app logic (windows far off screen, state from `durum`)
    and draws what the windows show into a PNG. demo='sosyal' stacks two
    Clawds, starts a chat, a cat visit and a hover label."""
    app = App(durum, snapshot=True)
    app.scale = 4
    app.next_chat = app.next_cat = 1e18
    random.seed(4)
    if demo == "aksesuar":
        app.area = (0, 0, 1240, 300)
        demo_t = [("Video kurgu düzenlemesi", "Video & Kurgu", "video"),
                  ("Web uygulaması arayüzü", "Geliştirme", "kod"),
                  ("Sosyal medya reels klibi", "Sosyal Medya", "bosta"),
                  ("Marka brief sunumu", "Tasarım", "bosta"),
                  ("Drone çekim stabilizasyonu", "Prodüksiyon", "bosta"),
                  ("QR Kod Uygulaması", "Geliştirme", "kod"),
                  ("Kamera lens rehberi", "", "bosta"),
                  ("Etkinlik tanıtım klibi", "", "bosta"),
                  ("Blender 3D ürün sahnesi", "", "bosta")]
        app.titles = {f"demo-{i}": {"title": t, "archived": False, "local": f"local_demo{i}", "unread": False, "ask": ""}
                      for i, (t, g_, _) in enumerate(demo_t)}
        app.groups = {f"local_demo{i}": g_ for i, (t, g_, _) in enumerate(demo_t)}
        app.sweat = 1
    if demo == "uyari":
        app.titles = {
            "demo-0": {"title": "Proje Raporu PDF", "archived": False, "unread": True, "ask": ""},
            "demo-1": {"title": "Sosyal Medya Planı", "archived": False, "unread": False,
                       "ask": "Değişiklikleri yayınlamamı onaylıyor musun?"},
        }
    app.poll()
    sids = sorted(app.clawds)
    cs = [app.clawds[s] for s in sids]
    S = app.scale
    step = 134 if demo == "aksesuar" else 196
    for i, c in enumerate(cs):
        c.spawning, c.x, c.y = False, 20 + i * step, app.ground()
        c.shown_since -= 10
        c.dir = 1
    if demo == "sosyal":
        a, b, p, q, k = cs[:5]
        a.x = 40
        b.x, b.y = a.x + 6 * S, 30          # dropped above a's head
        b.try_stack()
        p.x, q.x = 330, 330 + 0.7 * p.w
        app.start_chat(p, q)
        k.x = 700
        k.social = {"type": "kedi"}
        ticks = 30
    if demo == "uyari":
        cs[4].mode = "dans"
        for _ in range(3):
            app.tick_n += 1
            for c in cs:
                c.tick()
        hx, hy = cs[2].head()
        cs[3].x, cs[3].y = hx - cs[3].w / 2, 10
        cs[3].try_stack()
        ticks = 14
    for _ in range(ticks):
        app.tick_n += 1
        for c in cs:
            c.tick()
    if demo == "uyari":
        cs[1].show_bubble(keep=True)
    elif demo == "sosyal":
        cs[4].show_tip()
    else:
        for i in (0, 3):
            if i < len(cs):
                cs[i].show_bubble(keep=True)
    app.root.update()
    SW, SH = app.area[2], app.area[3] + 40
    sky, bar = hex_rgb("#56708f"), hex_rgb("#1f2430")
    img = [[sky if y < app.area[3] else bar for _ in range(SW)] for y in range(SH)]

    def put(px, ox, oy):
        for y, row in enumerate(px):
            if 0 <= oy + y < SH:
                dst = img[oy + y]
                for x, col in enumerate(row):
                    if col is not None and 0 <= ox + x < SW:
                        dst[ox + x] = col

    def put_box(c, key, box):
        bw, bh, px = box
        cx, bottom = c.anchors[key]
        put(px, int(max(0, min(SW - bw, cx - bw / 2))), int(bottom - bh))

    for c in sorted(cs, key=lambda c: -c.y):
        g = app.compose(*c.last_frame, c.acc, app.sweat)
        put([[hex_rgb(col) if col else None for col in row for _ in range(S)] for row in g.p for _ in range(S)],
            int(c.x), int(c.y))
        fl = c.flag()
        if fl:                                   # the sidebar dot, as drawn on the canvas
            col, ring = hex_rgb(BLUE if fl == "mavi" else AMBER), hex_rgb(WH)
            r = 2.5 * S
            cx, cy = 4 * S, 4 * S
            put([[col if (x - cx) ** 2 + (y - cy) ** 2 <= (r - S / 2) ** 2 else ring if (x - cx) ** 2 + (y - cy) ** 2 <= r * r
                  else None for x in range(10 * S)] for y in range(10 * S)], int(c.x), int(c.y))
    for c in cs:
        if c.bubble:
            t1, t2, t3 = c.bubble_text()
            put_box(c, "bubble", gdi_box([(t1, 10, True, "#2b2b2b"), (t2, 9, False, "#b4532f"), (t3, 8, False, "#8a8a8a")],
                                         BUBBLE_BG, O, buttons=("Yazışmayı aç", "Bu Clawd'u kaldır", "Clawd'u tamamen kapat")))
        if c.speech:
            put_box(c, "speech", gdi_box([(c.speech_text, 9, False, "#222222")], WH, G3, bw=1, padx=7, pady=3))
        if demo == "uyari" and c.mode:
            rows = [(c.label(), 9, True, "#2b2b2b"), ("Yazıya tıkla: bir kez yapar · Kutu: hep yapar", 8, False, "#8a8a8a")]
            rows += [(("☑  " if c.mode == a else "☐  ") + t, 9, c.mode == a, O if c.mode == a else "#2b2b2b") for a, t in MENU]
            rows.append(("■  Durdur, normale dön", 9, True, "#b4532f"))
            bw, bh, px = gdi_box(rows, BUBBLE_BG, O, max_w=260)
            put(px, int(min(SW - bw, c.x - bw + 30)), max(0, int(c.y + c.h * 0.6 - bh)))
        if c.tip:
            put_box(c, "tip", gdi_box([(c.label(), 9, True, "#ffffff")], "#2b2b2b", "#2b2b2b", bw=0, padx=8, pady=3))
    write_png(out, SW, SH, [bytes(v for px in r for v in px) for r in img])
    app.quit()


# ---------------------------------------------------------------- main
def send(msg, read=False):
    c = socket.create_connection(("127.0.0.1", PORT), timeout=2)
    c.sendall(msg)
    data = b""
    if read:
        while True:
            part = c.recv(65536)
            if not part:
                break
            data += part
    c.close()
    return data


def dev_install():
    """Standalone desktop app always manages its own %LOCALAPPDATA%\\Clawd folder."""
    return None


def find_pythonw():
    root = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python")
    for d in sorted(glob.glob(os.path.join(root, "Python3*")), reverse=True):
        if os.path.exists(os.path.join(d, "pythonw.exe")):
            return os.path.join(d, "pythonw.exe")
    return None


def frozen_entry(args):
    """Clawd.exe: returns True when it handled the start itself."""
    import subprocess
    if "--tg" in args:
        k = args.index("--tg")
        tg_send(args[k + 1], args[args.index("--metin") + 1] if "--metin" in args else "", "--dene" in args)
        return True
    forced = "--kurulum" in args
    dev = dev_install()
    if dev and not forced and not os.environ.get("CLAWD_VERI"):
        py = find_pythonw()
        if py:                                   # this PC: open the dev install, like the small launcher
            subprocess.Popen([py, "-I", dev, "--ac"], creationflags=0x08000000, cwd=os.path.dirname(dev))
            return True
    installed = os.path.exists(os.path.join(HERE, "kurulum.json"))
    if forced or not installed:
        import kurulum
        kurulum.run(HERE, RES)
        return True
    target = os.path.join(HERE, "Clawd.exe")
    if os.path.exists(target) and os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(target) \
            and not any(a.startswith("--") and a not in ("--ac",) for a in args):
        subprocess.Popen([target, "--ac"], creationflags=0x08000000)
        return True
    return False


def main():
    args = sys.argv[1:]
    if FROZEN and frozen_entry(args):
        return
    durum = DURUM
    if "--durum" in args:
        durum = args[args.index("--durum") + 1]
    if "--karne" in args:
        k = args.index("--karne")
        day = args[k + 1] if len(args) > k + 1 and not args[k + 1].startswith("--") else time.strftime("%Y-%m-%d")
        global GUNLUK_DIR
        if "--gunluk" in args:
            GUNLUK_DIR = args[args.index("--gunluk") + 1]
        titles, groups = desktop_titles({}), desktop_groups({})
        out = os.path.join(KARNE_DIR, f"karne_{day}.png")
        os.makedirs(KARNE_DIR, exist_ok=True)
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
        print(make_karne(day, out, titles, load_rules(), groups))
        print(out)
        return
    if "--gece-ozeti" in args:
        day = args[args.index("--gun") + 1] if "--gun" in args else None
        if "--gunluk" in args:
            globals()["GUNLUK_DIR"] = args[args.index("--gunluk") + 1]
        print(night_reel(dry="--dene" in args, day=day))
        return
    if "--zamanla" in args:
        print(schedule_night_reel())
        return
    if "--sheet" in args:
        make_sheet(args[args.index("--sheet") + 1])
        return
    if "--snapshot" in args:
        snapshot(args[args.index("--snapshot") + 1], durum, demo=args[args.index("--demo") + 1] if "--demo" in args else None)
        return
    view = args[args.index("--gorunum") + 1] if "--gorunum" in args and len(args) > args.index("--gorunum") + 1 else None
    # Single instance: whoever holds the port is the running copy. A second
    # start (Clawd.bat while running) only asks it to refresh.
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    except Exception:
        pass
    try:
        s.bind(("127.0.0.1", PORT))
    except OSError:
        s.close()
        try:
            if "--status" in args:
                sys.stdout.buffer.write(send(b"status", read=True) + b"\n")
            else:
                send(b"quit" if "--stop" in args else (b"gorunum " + view.encode()) if view else b"refresh")
        except Exception:
            pass
        return
    if "--stop" in args or "--status" in args:
        s.close()
        print("Clawd çalışmıyor")
        return
    s.listen(64)
    s.setblocking(False)
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    try:
        open(LOG, "w").close()
    except Exception:
        pass
    os.makedirs(durum, exist_ok=True)
    try:
        App(durum, server=s, view=view).run()
    except Exception as ex:
        log("fatal", repr(ex))
    finally:
        s.close()


if __name__ == "__main__":
    main()
