# Clawd modunun yardımcısı: mod kodu yalıtılmış çalıştığı için fareyi ve
# Clawd masaüstü uygulamasının dosyalarını göremez; bunları bu küçük betik
# okur ve satır satır JSON olarak moda yazar. Mod kapanınca (boru kapanır ya
# da ana süreç ölür) kendisi de çıkar. Yalnızca standart kütüphane.
#
#   python -I yardimci.py <cli oturum kimliği> <ana süreç pid>
#
# Satırlar:
#   {"t":"imlec","x":..,"y":..,"pen":[sol,üst,sağ,alt]|null,"dpi":96,"on":true}
#   {"t":"yer","x":..,"y":..,"pen":[...]}   Clawd'ın ekranda bulunan göz ortası (fiziksel piksel)
#   {"t":"bilgi","aks":{"kafa":"baret",...},"ter":0|1|2,"rozet":"bandaj"|"madalya"|"","baslik":"..."}
#   {"t":"nabiz"}   her 5 saniyede bir; boru kapanmışsa yazma hata verir, çıkarız
import ctypes, ctypes.wintypes as wt, json, os, sys, time

SID = sys.argv[1] if len(sys.argv) > 1 else ""
PARENT = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 0
CLAWD_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32
try:
    u32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))   # imleç ve pencere aynı (fiziksel) ölçüde
except Exception:
    pass


def out(obj):
    sys.stdout.write(json.dumps(obj) + "\n")     # ASCII: borunun kod sayfası Türkçe harfleri bozmasın
    sys.stdout.flush()


def parent_alive():
    if not PARENT:
        return True
    h = k32.OpenProcess(0x1000, False, PARENT)     # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = wt.DWORD()
    ok = k32.GetExitCodeProcess(h, ctypes.byref(code))
    k32.CloseHandle(h)
    return bool(ok) and code.value == 259          # STILL_ACTIVE


def exe_of(hwnd):
    pid = wt.DWORD()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    h = k32.OpenProcess(0x1000, False, pid.value)
    if not h:
        return ""
    buf = ctypes.create_unicode_buffer(520)
    size = wt.DWORD(520)
    ok = k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size))
    k32.CloseHandle(h)
    return os.path.basename(buf.value).lower() if ok else ""


def rect_of(hwnd):
    r = wt.RECT()
    if not u32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    return [r.left, r.top, r.right, r.bottom]


def claude_window():
    """Claude masaüstü uygulamasının ana penceresi: öndeyse o, değilse en büyüğü."""
    fg = u32.GetForegroundWindow()
    if fg and exe_of(fg) == "claude.exe" and not u32.IsIconic(fg):
        return fg
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def each(hwnd, _):
        if u32.IsWindowVisible(hwnd) and not u32.IsIconic(hwnd) and u32.GetWindowTextLengthW(hwnd) > 0:
            if exe_of(hwnd) == "claude.exe":
                r = rect_of(hwnd)
                if r and r[2] - r[0] > 300 and r[3] - r[1] > 300:
                    found.append(((r[2] - r[0]) * (r[3] - r[1]), hwnd))
        return True

    u32.EnumWindows(each, 0)
    return max(found)[1] if found else None


# Clawd'ın ekrandaki yeri: mod kendi yerini bilemez, o yüzden pencerenin alt
# kısmında Clawd'ın gövde rengini (modun 6 rengi) ve koyu gözlerini ararız.
SKINS = [bytes((b, g, r)) for r, g, b in (
    (0xD9, 0x77, 0x57), (0x5B, 0x8D, 0xEF), (0x5B, 0xAA, 0x6A),
    (0x9B, 0x6B, 0xD6), (0xE7, 0x7B, 0xA6), (0xDD, 0xA6, 0x3A))]
EYE = bytes((0x1F, 0x1D, 0x1D))     # #1d1d1f, BGR
CELL = 8


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG),
                ("biPlanes", wt.WORD), ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                ("biSizeImage", wt.DWORD), ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG),
                ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]


def grab(x, y, w, h):
    """Ekranın bir bölgesi, üstten alta BGRA bayt dizisi."""
    g32 = ctypes.windll.gdi32
    sdc = u32.GetDC(None)
    mdc = g32.CreateCompatibleDC(sdc)
    bmp = g32.CreateCompatibleBitmap(sdc, w, h)
    old = g32.SelectObject(mdc, bmp)
    try:
        g32.BitBlt(mdc, 0, 0, w, h, sdc, x, y, 0x00CC0020)     # SRCCOPY
        bi = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(w * h * 4)
        g32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
        return buf.raw
    finally:
        g32.SelectObject(mdc, old)
        g32.DeleteObject(bmp)
        g32.DeleteDC(mdc)
        u32.ReleaseDC(None, sdc)


def find_clawd(buf, w, h):
    """BGRA görüntüde Clawd'ın göz ortası (x, y) ya da None.

    Gövde rengindeki pikseller 8 px'lik hücrelerde kümelenir; içinde koyu göz
    pikseli olan, yatay (en/boy ~1.2-3.5) ve 18-160 px genişlikteki kümeler aday.
    Konuşmadaki ekran görüntülerinde de Clawd olabilir: en alttaki seçilir."""
    stride = w * 4
    cells = set()
    for skin in SKINS:
        for row in range(0, h, 2):
            base = row * stride
            end = base + stride
            at = buf.find(skin, base, end)
            while at >= 0:
                if (at - base) % 4 == 0:
                    cells.add((((at - base) // 4) // CELL, row // CELL))
                at = buf.find(skin, at + 4, end)
    best = None
    while cells:
        stack = [cells.pop()]
        group = []
        while stack:
            c = stack.pop()
            group.append(c)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    nb = (c[0] + dx, c[1] + dy)
                    if nb in cells:
                        cells.remove(nb)
                        stack.append(nb)
        x0 = min(c[0] for c in group) * CELL
        x1 = (max(c[0] for c in group) + 1) * CELL
        y0 = min(c[1] for c in group) * CELL
        y1 = (max(c[1] for c in group) + 1) * CELL
        bw, bh = x1 - x0, y1 - y0
        if not (18 <= bw <= 160 and 1.2 <= bw / max(bh, 1) <= 3.5):
            continue
        ex = ey = k = 0
        for row in range(y0, min(y1, h)):
            base = row * stride
            at = buf.find(EYE, base + x0 * 4, base + min(x1, w) * 4)
            while at >= 0:
                if (at - base) % 4 == 0:
                    ex += (at - base) // 4
                    ey += row
                    k += 1
                at = buf.find(EYE, at + 4, base + min(x1, w) * 4)
        if k < 4:
            continue
        spot = ((x0 + x1) // 2, ey // k)
        if best is None or spot[1] > best[1]:
            best = spot
    return best


def clawd_on_screen(box):
    """Claude penceresinin alt yarısında Clawd'ın göz ortası, ekran pikseli."""
    left, top, right, bottom = box
    w = right - left
    y = top + (bottom - top) * 2 // 5
    h = bottom - y
    if w < 100 or h < 50:
        return None
    try:
        spot = find_clawd(grab(left, y, w, h), w, h)
    except Exception:
        return None
    return (left + spot[0], y + spot[1]) if spot else None


def info_lines():
    """Masaüstü Clawd'ının kurallarıyla aksesuar, ter ve dünün rozeti."""
    try:
        sys.path.insert(0, CLAWD_DIR)
        import clawd
    except Exception:
        return None
    titles, groups = {}, {}

    def read():
        t = clawd.desktop_titles(titles).get(SID) or {}
        g = clawd.desktop_groups(groups).get(t.get("local", ""), "")
        st = clawd.load_json(os.path.join(clawd.DURUM, SID + ".json"), {}) if SID else {}
        title = t.get("title") or ""
        aks = dict(clawd.pick_accessories(clawd.load_rules(), g, title or st.get("etiket", ""), st.get("cwd", "")))
        rozet = ""
        y = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400))
        mins = clawd.karne_data_dir(y, clawd.GUNLUK_DIR).get(SID)
        if mins:
            work = sum(v for k, v in mins.items() if k not in ("onay", "hata", "_hata_sayisi"))
            errors = mins.get("_hata_sayisi", 0)
            rozet = "bandaj" if errors >= 3 else "madalya" if work >= 30 and errors == 0 else ""
        return {"t": "bilgi", "aks": aks, "ter": clawd.sweat_level(clawd.read_usage()), "rozet": rozet, "baslik": title}

    return read


def main():
    read_info = info_lines()
    last_pos = None
    last_win = None
    win = None
    win_at = 0.0
    info_at = 0.0
    last_info = None
    seen_at = 0.0
    last_spot = None
    beat_at = time.time()
    pt = wt.POINT()
    while True:
        now = time.time()
        if now - win_at > 2:
            win = claude_window()
            win_at = now
        if win and now - seen_at > 1.5:
            seen_at = now
            box = rect_of(win)
            # Yalnızca Claude öndeyken bakarız: arkadaysa ekrandaki başka pencerenin pikselleri olur.
            if box and not u32.IsIconic(win) and u32.GetForegroundWindow() == win:
                spot = clawd_on_screen(box)
                if spot and (last_spot is None or abs(spot[0] - last_spot[0]) + abs(spot[1] - last_spot[1]) > 3):
                    out({"t": "yer", "x": spot[0], "y": spot[1], "pen": box})
                    last_spot = spot
                    beat_at = now
        if u32.GetCursorPos(ctypes.byref(pt)):
            pos = (pt.x, pt.y)
            box = rect_of(win) if win else None
            moved = last_pos is None or abs(pos[0] - last_pos[0]) + abs(pos[1] - last_pos[1]) >= 4
            if moved or box != last_win:
                dpi = u32.GetDpiForWindow(win) if win else 96
                out({"t": "imlec", "x": pos[0], "y": pos[1], "pen": box, "dpi": dpi or 96,
                     "on": bool(win) and u32.GetForegroundWindow() == win})
                last_pos, last_win = pos, box
                beat_at = now
        if read_info and now - info_at > 20:
            info_at = now
            try:
                info = read_info()
            except Exception:
                info = None
            if info and info != last_info:
                out(info)
                last_info = info
                beat_at = now
        if now - beat_at > 5:
            if not parent_alive():
                return
            out({"t": "nabiz"})
            beat_at = now
        time.sleep(0.04)     # 25 Hz: gözler fareye gecikmeden yetişsin


if __name__ == "__main__":
    try:
        main()
    except (BrokenPipeError, OSError, KeyboardInterrupt):
        pass
