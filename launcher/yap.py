# Builds Clawd.exe: a tiny launcher with the Clawd logo embedded.
#   python -I yap.py            -> launcher/clawd.ico, launcher/Clawd.exe
# Uses the C# compiler that ships with Windows (.NET Framework 4), nothing to install.
import os, sys, struct, zlib, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import clawd as C

CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"


def png_rgba(w, h, px):
    raw = b"".join(b"\x00" + bytes(v for p in row for v in p) for row in px)
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def clawd_pixels():
    g = C.a_yuru()[1]
    cells = [(x, y, c) for y, row in enumerate(g.p) for x, c in enumerate(row) if c]
    x0, y0 = min(x for x, _, _ in cells), min(y for _, y, _ in cells)
    return [(x - x0, y - y0, c) for x, y, c in cells]           # 16 x 8


def icon(size):
    cells = clawd_pixels()
    px = [[(0, 0, 0, 0)] * size for _ in range(size)]
    bg = size >= 48
    if bg:                                    # rounded dark tile
        r = size * 0.22
        for y in range(size):
            for x in range(size):
                dx = max(r - x - 0.5, 0, x + 0.5 - (size - r))
                dy = max(r - y - 0.5, 0, y + 0.5 - (size - r))
                if dx * dx + dy * dy <= r * r:
                    px[y][x] = (38, 42, 53, 255)
    scale = {16: 1, 24: 1, 32: 2, 48: 2, 64: 3, 256: 13}[size]
    ox = (size - 16 * scale) // 2
    oy = (size - 8 * scale) // 2 + (scale if bg else 0)
    for x, y, c in cells:
        r_, g_, b_ = C.hex_rgb(c)
        for yy in range(scale):
            for xx in range(scale):
                px[oy + y * scale + yy][ox + x * scale + xx] = (r_, g_, b_, 255)
    if bg:                                    # a little ground line under the feet
        gy = oy + 8 * scale + max(1, scale // 2)
        for x in range(ox - scale, ox + 16 * scale + scale):
            for t in range(max(1, scale // 3)):
                if 0 <= gy + t < size and 0 <= x < size:
                    px[gy + t][x] = (217, 119, 87, 255)
    return png_rgba(size, size, px)


def write_ico(path):
    sizes = [16, 24, 32, 48, 64, 256]
    imgs = [icon(s) for s in sizes]
    head = struct.pack("<HHH", 0, 1, len(sizes))
    off = 6 + 16 * len(sizes)
    entries = b""
    for s, data in zip(sizes, imgs):
        entries += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(data), off)
        off += len(data)
    with open(path, "wb") as f:
        f.write(head + entries + b"".join(imgs))
    with open(os.path.join(HERE, "clawd_256.png"), "wb") as f:
        f.write(imgs[-1])


if __name__ == "__main__":
    ico = os.path.join(HERE, "clawd.ico")
    write_ico(ico)
    out = os.path.join(HERE, "Clawd.exe")
    r = subprocess.run([CSC, "/nologo", "/target:winexe", "/optimize+", f"/win32icon:{ico}",
                        "/r:System.Windows.Forms.dll", f"/out:{out}", os.path.join(HERE, "Clawd.cs")],
                       capture_output=True, text=True)
    print(r.stdout, r.stderr)
    print("exe:", out if r.returncode == 0 else "HATA")
