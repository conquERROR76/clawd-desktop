# Makes the pixel sprites for the memory film from Clawd's own pixel engine,
# so the remembered Clawd is the same one on the desktop. 1 px = 1 logical
# pixel; the composition scales them up with image-rendering: pixelated.
import os, sys, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import clawd as C

OUT = os.path.join(HERE, "assets")
os.makedirs(OUT, exist_ok=True)


def png(path, rows):
    h, w = len(rows), len(rows[0])
    raw = b"".join(b"\x00" + bytes(v for c in row for v in ((*C.hex_rgb(c), 255) if c else (0, 0, 0, 0))) for row in rows)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def save_grid(name, g, box):
    x0, y0, x1, y1 = box
    png(os.path.join(OUT, name + ".png"), [row[x0:x1] for row in g.p[y0:y1]])
    print(name, x1 - x0, "x", y1 - y0)


# Clawd: every pose on the same 20x12 box so swapping poses never jumps
CB = (6, 12, 26, 24)


def clawd_pose(name, **kw):
    g = C.Grid()
    C.clawd(g, 10, C.STAND_Y, **kw)
    save_grid(name, g, CB)


clawd_pose("clawd_stand", look=1)
clawd_pose("clawd_walkA", legs="walkA", look=1)
clawd_pose("clawd_walkB", legs="walkB", look=1)
clawd_pose("clawd_sneakA", legs="walkA", look=1, eyes="down", la="up", ra="low")
clawd_pose("clawd_sneakB", legs="walkB", look=1, eyes="down", la="low", ra="up")
clawd_pose("clawd_reach", look=1, ra="reach", la="low")
clawd_pose("clawd_happy", eyes="happy", look=1, ra="reach", la="low")
clawd_pose("clawd_shock", eyes="wide", la="up", ra="up", legs="short")
g = C.Grid(); C.clawd(g, 11, C.STAND_Y - 2, eyes="wide", bw=10, bh=8, la="up", ra="up"); save_grid("clawd_stretch", g, CB)
g = C.Grid(); C.clawd(g, 9, C.STAND_Y + 2, eyes="closed", bw=14, bh=5, legs="none", la="none", ra="none"); save_grid("clawd_squash", g, CB)

# the cat, facing left, on a 12x9 box
CATB = (0, 0, 12, 9)


def cat_pose(name, **kw):
    g = C.Grid()
    C.cat(g, 1, 1, **kw)
    if not kw.get("eyes_open", True):            # closed eyes: a soft dark line, not black dots
        g.p = [[("#4a4b52" if c == C.K else c) for c in row] for row in g.p]
        g.r(2, 3, 3, 1, "#4a4b52"); g.r(1, 3, 1, 1, C.CAT)
    save_grid(name, g, CATB)


cat_pose("cat_sleep", eyes_open=False, legs=2, tail=0)
cat_pose("cat_sleep2", eyes_open=False, legs=2, tail=1)
cat_pose("cat_awake", eyes_open=True, legs=2, tail=1)
cat_pose("cat_walkA", eyes_open=True, legs=0, tail=0)
cat_pose("cat_walkB", eyes_open=True, legs=1, tail=1)
# hissing: back arched, fur up, mouth open, tail bottle-brush
g = C.Grid()
C.cat(g, 1, 1, eyes_open=True, legs=0, tail=0)
for x in range(3, 9):
    g.r(x, 3 - (1 if x in (4, 5, 6) else 0), 1, 1, C.CAT)
for x in (3, 5, 7):
    g.r(x, 1, 1, 1, C.CAT)
g.r(1, 4, 1, 1, C.RED)
g.r(9, 1, 2, 4, C.CAT)
save_grid("cat_hiss", g, CATB)

# cardboard box (front), with the handle hole; and the same with eyes peeking
BOX, BOXD, TAPE, HOLE = "#c8955a", "#9c6c3a", "#e7c08a", "#3a2614"
g = C.Grid()
g.r(0, 2, 18, 9, BOX); g.r(15, 2, 3, 9, BOXD); g.r(0, 2, 18, 1, TAPE)
g.r(-1, 0, 5, 2, BOXD); g.r(14, 0, 5, 2, BOXD)            # open flaps
g.r(5, 5, 7, 2, HOLE)
save_grid("box", g, (0, 0, 18, 11))
g.r(5, 5, 7, 2, C.O); g.r(6, 5, 1, 2, C.K); g.r(10, 5, 1, 2, C.K)      # Clawd face in the hole
save_grid("box_eyes", g, (0, 0, 18, 11))

# scenery
g = C.Grid()
g.blob(7, 6, 6, 5, "#4f9a52"); g.blob(5, 4, 3, 2, "#6fbf6a"); g.r(6, 11, 3, 9, C.WOODD)
save_grid("tree", g, (0, 0, 15, 20))
g = C.Grid(); g.r(0, 0, 12, 2, "#c0504d"); g.r(0, 2, 12, 1, "#8f3a37"); save_grid("cushion", g, (0, 0, 12, 3))
g = C.Grid(); C.glyph(g, 0, 0, "z4", C.ZC); save_grid("zzz", g, (0, 0, 4, 4))
g = C.Grid(); g.r(0, 0, 2, 5, C.YEL); g.r(0, 6, 2, 2, C.YEL); save_grid("bang", g, (0, 0, 2, 8))
g = C.Grid(); C.glyph(g, 0, 0, "heart", C.C4); save_grid("heart", g, (0, 0, 5, 4))
