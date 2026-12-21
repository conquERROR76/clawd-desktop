# First-run setup screen of the packaged Clawd.exe (another PC).
# Finds Claude's files, asks only what it can't find, installs Clawd into
# %LOCALAPPDATA%\Clawd and adds the hooks to Claude Code's settings.json
# (with a backup). Also updates settings or removes Clawd again.
import os, sys, json, glob, shutil, subprocess, time, zipfile, webbrowser

TASK = "Clawd Gece Ozeti"
EVENTS = ["SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "PostToolUseFailure",
          "Notification", "PermissionRequest", "Stop", "SessionEnd", "PreCompact"]
LOOKS = [  # what the person picks per sidebar group -> accessory slots
    ("Yok", {}), ("Kırmızı fular", {"boyun": "fular"}), ("Baret + enjektör", {"kafa": "baret", "el": "injector"}),
    ("Mor takım elbise", {"govde": "takim-mor"}), ("Taç", {"kafa": "tac"}), ("Kırmızı kep", {"kafa": "kep-kirmizi"}),
    ("Bere", {"kafa": "bere"}), ("Pervaneli şapka", {"kafa": "pervane"}), ("Papyon", {"boyun": "papyon"}),
    ("Boyunda kamera", {"boyun": "kamera"}), ("Gözlük", {"yuz": "gozluk"}), ("3D gözlük", {"yuz": "gozluk-3d"}),
]
CREAM, ORANGE, INK, MUTED = "#fff8ec", "#d97757", "#2b2b2b", "#8a7a6a"


def claude_data_dirs():
    base = os.environ.get("LOCALAPPDATA", "")
    return sorted({os.path.dirname(os.path.dirname(os.path.dirname(p))) for p in
                   glob.glob(os.path.join(base, "Claude-Data", "*", "claude-code-sessions", "*", "*"))})


def settings_path():
    return os.environ.get("CLAWD_AYAR") or os.path.join(os.path.expanduser("~"), ".claude", "settings.json")


def ffmpeg_ok():
    return shutil.which("ffmpeg") is not None


def add_hooks(path, hook_exe):
    """Adds Clawd's hooks, keeping everything else. Returns the backup path."""
    data = {}
    backup = None
    if os.path.exists(path):
        backup = path + ".bak-clawd-" + time.strftime("%Y%m%d-%H%M%S")
        shutil.copy2(path, backup)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    hooks = data.setdefault("hooks", {})
    for ev in EVENTS:
        lst = [e for e in hooks.get(ev, []) if "clawd_hook" not in json.dumps(e)]
        h = {"type": "command", "command": hook_exe, "timeout": 10}
        if ev != "SessionEnd":
            h["async"] = True
        entry = {"hooks": [h]}
        if ev in ("PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest"):
            entry = {"matcher": "*", **entry}
        hooks[ev] = lst + [entry]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    return backup


def remove_hooks(path):
    if not os.path.exists(path):
        return
    shutil.copy2(path, path + ".bak-clawd-" + time.strftime("%Y%m%d-%H%M%S"))
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    for ev, lst in list(data.get("hooks", {}).items()):
        keep = [e for e in lst if "clawd_hook" not in json.dumps(e)]
        if keep:
            data["hooks"][ev] = keep
        else:
            del data["hooks"][ev]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def set_plugin_dir(path, mod_dir, enable):
    """Safely add or remove mod_dir inside settings.json -> env.CLAUDE_CODE_PLUGIN_DIRS."""
    if not enable and not os.path.exists(path):
        return
    data = {}
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    env = data.setdefault("env", {}) if enable else data.get("env")
    if not isinstance(env, dict):
        if not enable:
            return
        env = {}
        data["env"] = env
    raw = str(env.get("CLAUDE_CODE_PLUGIN_DIRS") or "")
    sep = ";" if os.name == "nt" else ":"
    parts = [p.strip() for p in raw.split(sep) if p.strip()]
    norm_target = os.path.normcase(os.path.normpath(mod_dir))
    parts = [p for p in parts if os.path.normcase(os.path.normpath(p)) != norm_target]
    if enable:
        parts.append(os.path.normpath(mod_dir))
    if parts:
        env["CLAUDE_CODE_PLUGIN_DIRS"] = sep.join(parts)
    elif "CLAUDE_CODE_PLUGIN_DIRS" in env:
        del env["CLAUDE_CODE_PLUGIN_DIRS"]
    if not env and "env" in data:
        del data["env"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def shortcut(target, args=""):
    lnk = os.path.join(os.path.expanduser("~"), "Desktop", "Clawd.lnk")
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{l}');$s.TargetPath='{t}';$s.Arguments='{a}';"
          "$s.IconLocation='{t},0';$s.Description='Clawd masaüstü maskotları';$s.Save()").format(
        l=lnk.replace("'", "''"), t=target.replace("'", "''"), a=args)
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=0x08000000)
    return lnk


def install(data_dir, res, opts, log=print):
    import clawd as C
    os.makedirs(data_dir, exist_ok=True)
    exe = os.path.join(data_dir, "Clawd.exe")
    me = os.path.abspath(sys.executable)
    if os.path.normcase(me) != os.path.normcase(exe):
        shutil.copy2(me, exe)
        log("Clawd.exe kopyalandı")
    hook_dir = os.path.join(data_dir, "hook")
    with zipfile.ZipFile(os.path.join(res, "hook.zip")) as z:
        z.extractall(hook_dir)
    hook_exe = os.path.join(hook_dir, "clawd_hook", "clawd_hook.exe")
    log("hook programı açıldı")
    os.makedirs(os.path.join(data_dir, "ani"), exist_ok=True)
    for f in glob.glob(os.path.join(res, "ani", "bulut_*.png")):
        shutil.copy2(f, os.path.join(data_dir, "ani", os.path.basename(f)))
    settings = C.load_json(os.path.join(data_dir, "ayarlar.json"), {})
    settings.update({"ses": opts["ses"], "karne_telegram": opts["karne"], "paylasim_gizle": "oto"})
    C.save_json(os.path.join(data_dir, "ayarlar.json"), settings)
    if opts["telegram"] and opts.get("token") and opts.get("chat_id"):
        C.save_json(os.path.join(data_dir, "telegram.json"), {"token": opts["token"], "chat_id": opts["chat_id"]})
    rules = [{"ad": f"Grup: {g}", "proje": True, "anahtar": [g], **look}
             for g, look in opts["looks"].items() if look]
    rules += [r for r in C.DEFAULT_RULES["kurallar"] if not r.get("proje")]     # the themed ones fit anyone
    C.save_json(os.path.join(data_dir, "aksesuar.json"),
                {"_aciklama": C.DEFAULT_RULES["_aciklama"], "_surum": C.DEFAULT_RULES["_surum"], "kurallar": rules})
    backup = add_hooks(opts["settings"], hook_exe)
    log("hook'lar eklendi" + (f" (yedek: {os.path.basename(backup)})" if backup else ""))
    mod_dir = os.path.join(data_dir, "mod", "clawd")
    if opts.get("mod"):
        mod_zip = os.path.join(res, "mod.zip")
        if os.path.exists(mod_zip):
            with zipfile.ZipFile(mod_zip) as z:
                z.extractall(os.path.join(data_dir, "mod"))
        else:
            src_mod = os.path.join(res, "mod", "clawd")
            if os.path.isdir(src_mod) and os.path.normcase(os.path.abspath(src_mod)) != os.path.normcase(os.path.abspath(mod_dir)):
                shutil.copytree(src_mod, mod_dir, dirs_exist_ok=True)
        set_plugin_dir(opts["settings"], mod_dir, enable=True)
        log("Claude Code içi mod kuruldu (mesaj kutusu üstü Clawd)")
    else:
        set_plugin_dir(opts["settings"], mod_dir, enable=False)
    if opts["kisayol"]:
        shortcut(exe)
        log("masaüstüne kısayol kondu")
    if opts["reels"]:
        ok, err = C.schedule_night_reel(exe)
        log("gece özeti 00:00'a kuruldu" if ok else "gece özeti kurulamadı: " + err[:80])
    C.save_json(os.path.join(data_dir, "kurulum.json"), {"surum": 1, "tarih": time.strftime("%Y-%m-%d %H:%M"),
                                                         "settings": opts["settings"], "hook": hook_exe,
                                                         "mod": mod_dir if opts.get("mod") else ""})
    return exe


def uninstall(data_dir, delete_data):
    meta = json.load(open(os.path.join(data_dir, "kurulum.json"), encoding="utf-8")) if \
        os.path.exists(os.path.join(data_dir, "kurulum.json")) else {}
    set_path = meta.get("settings") or settings_path()
    remove_hooks(set_path)
    set_plugin_dir(set_path, meta.get("mod") or os.path.join(data_dir, "mod", "clawd"), enable=False)
    # only our own task: the one whose program lives in this Clawd folder
    q = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"(Get-ScheduledTask -TaskName '{TASK}' -ErrorAction SilentlyContinue).Actions.Execute"],
                       capture_output=True, text=True, creationflags=0x08000000).stdout.strip()
    if q and os.path.normcase(q).startswith(os.path.normcase(data_dir)):
        subprocess.run(["schtasks", "/Delete", "/TN", TASK, "/F"], capture_output=True, creationflags=0x08000000)
    lnk = os.path.join(os.path.expanduser("~"), "Desktop", "Clawd.lnk")
    if os.path.exists(lnk) and not os.environ.get("CLAWD_TEST"):
        os.remove(lnk)
    try:
        import socket
        c = socket.create_connection(("127.0.0.1", 47613), timeout=1); c.sendall(b"quit"); c.close()
    except Exception:
        pass
    if delete_data:     # the running exe may be inside: remove the folder a moment after we exit
        subprocess.Popen(f'cmd /c timeout /t 2 >nul & rmdir /s /q "{data_dir}"', creationflags=0x08000000)


def run(data_dir, res):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    sys.path.insert(0, res)
    import clawd as C
    installed = os.path.exists(os.path.join(data_dir, "kurulum.json"))
    root = tk.Tk()
    root.title("Clawd Desktop v1 — Kurulum")
    root.configure(bg=CREAM)
    root.resizable(False, False)
    try:
        root.iconbitmap(sys.executable)
    except Exception:
        pass
    pad = dict(padx=16)
    head = tk.Frame(root, bg=CREAM)
    head.pack(fill="x", pady=(14, 4), **pad)
    try:
        logo = tk.PhotoImage(file=os.path.join(res, "clawd_256.png")).subsample(4)
        tk.Label(head, image=logo, bg=CREAM).pack(side="left")
        root._logo = logo
    except Exception:
        pass
    tk.Label(head, text="Clawd Desktop v1\nMasaüstünde gezen Claude Code maskotları", bg=CREAM, fg=INK, justify="left",
             font=("Segoe UI", 13, "bold")).pack(side="left", padx=12)

    def section(title):
        tk.Label(root, text=title, bg=CREAM, fg=ORANGE, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 2), **pad)
        f = tk.Frame(root, bg=CREAM)
        f.pack(fill="x", **pad)
        return f

    # 1 where things are
    f = section("1 · Bulduğum yerler")
    dirs = claude_data_dirs()
    v_data = tk.StringVar(value=dirs[0] if dirs else "")
    v_set = tk.StringVar(value=settings_path())
    v_where = tk.StringVar(value=data_dir)

    def row(parent, label, var, hint, pick=None):
        r = tk.Frame(parent, bg=CREAM); r.pack(fill="x", pady=2)
        tk.Label(r, text=label, bg=CREAM, fg=INK, width=24, anchor="w", font=("Segoe UI", 9)).pack(side="left")
        tk.Entry(r, textvariable=var, width=52, font=("Segoe UI", 9),
                 state="normal" if pick else "readonly").pack(side="left")
        if pick:
            tk.Button(r, text="Değiştir…", command=pick, relief="flat", bg="#f1dfcd", font=("Segoe UI", 8)).pack(side="left", padx=4)
        tk.Label(parent, text=hint, bg=CREAM, fg=MUTED, font=("Segoe UI", 8), anchor="w").pack(fill="x")
    row(f, "Claude uygulamasının verisi", v_data,
        "Bulundu ✓" if dirs else "Bulamadım. Genelde %LOCALAPPDATA%\\Claude-Data\\claude_… klasörüdür.",
        lambda: v_data.set(filedialog.askdirectory(initialdir=os.environ.get("LOCALAPPDATA", "")) or v_data.get()))
    row(f, "Claude Code ayar dosyası", v_set,
        ("Var ✓ " if os.path.exists(settings_path()) else "Yok, oluşturulacak. ") +
        "Hook satırları buraya eklenir, eski hali yedeklenir. Genelde C:\\Users\\<ad>\\.claude\\settings.json",
        lambda: v_set.set(filedialog.asksaveasfilename(initialfile="settings.json", defaultextension=".json") or v_set.get()))
    row(f, "Kurulum klasörü", v_where, "Clawd'un kendi dosyaları (durum, ayarlar, karneler) burada durur.")

    # 2 options
    f = section("2 · Neler olsun?")
    testing = bool(os.environ.get("CLAWD_TEST"))     # sandbox test: no shortcut, nothing started
    v_mod = tk.BooleanVar(value=True)
    v_ses, v_kis, v_tg = tk.BooleanVar(value=True), tk.BooleanVar(value=not testing), tk.BooleanVar(value=False)
    v_karne, v_reels = tk.BooleanVar(value=False), tk.BooleanVar(value=False)
    v_token, v_chat = tk.StringVar(), tk.StringVar()
    for text, var in (("Claude Code içi mod (mesaj kutusunun üstünde yaşayan Clawd, /clawd komutları)", v_mod),
                      ("Sesler (doğunca, kapanınca, iş bitince kısa sesler)", v_ses),
                      ("Masaüstüne Clawd kısayolu", v_kis)):
        tk.Checkbutton(f, text=text, variable=var, bg=CREAM, activebackground=CREAM, font=("Segoe UI", 9)).pack(anchor="w")
    tk.Checkbutton(f, text="Telegram (bir Clawd 10 dk seni beklerse fotoğrafı telefonuna gelir)", variable=v_tg,
                   bg=CREAM, activebackground=CREAM, font=("Segoe UI", 9)).pack(anchor="w")
    tgf = tk.Frame(f, bg=CREAM); tgf.pack(fill="x", padx=24)
    for label, var in (("Bot token", v_token), ("Chat id", v_chat)):
        r = tk.Frame(tgf, bg=CREAM); r.pack(fill="x", pady=1)
        tk.Label(r, text=label, bg=CREAM, width=10, anchor="w", font=("Segoe UI", 9)).pack(side="left")
        tk.Entry(r, textvariable=var, width=46, show="•" if label == "Bot token" else "", font=("Segoe UI", 9)).pack(side="left")
    tk.Label(tgf, text="Telegram'da @BotFather ile bot aç → token; bota bir mesaj yaz → chat id (@userinfobot söyler).",
             bg=CREAM, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w")
    tk.Checkbutton(f, text="Gün sonu karnesi 23:30'da Telegram'a", variable=v_karne, bg=CREAM, activebackground=CREAM,
                   font=("Segoe UI", 9)).pack(anchor="w")
    reels_cb = tk.Checkbutton(f, text="Gece 00:00'da günün reels özeti Telegram'a (o gün Clawd açıldıysa)",
                              variable=v_reels, bg=CREAM, activebackground=CREAM, font=("Segoe UI", 9))
    reels_cb.pack(anchor="w")
    if not ffmpeg_ok():
        reels_cb.configure(state="disabled", text=reels_cb.cget("text") + "  — ffmpeg yok, kapalı")
    tk.Label(f, text="Token terlemesi ve kullanım halkaları, 'kullanım paneli' modu olan bilgisayarda kendiliğinden açılır.",
             bg=CREAM, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))

    # 3 looks per sidebar group
    f = section("3 · Proje kıyafetleri (Claude'daki klasör gruplarına göre)")
    groups = sorted(set(C.desktop_groups({}).values()))
    looks = {}
    if not groups:
        tk.Label(f, text="Claude'da henüz grup yok. Sonra kurulumu tekrar açıp ekleyebilirsin.", bg=CREAM, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w")
    for g in groups[:8]:
        r = tk.Frame(f, bg=CREAM); r.pack(fill="x", pady=1)
        tk.Label(r, text=g, bg=CREAM, width=34, anchor="w", font=("Segoe UI", 9)).pack(side="left")
        v = tk.StringVar(value="Yok")
        ttk.Combobox(r, textvariable=v, values=[n for n, _ in LOOKS], state="readonly", width=22).pack(side="left")
        looks[g] = v

    status = tk.Label(root, text="", bg=CREAM, fg=ORANGE, font=("Segoe UI", 9), anchor="w", justify="left")
    status.pack(fill="x", pady=(10, 0), **pad)

    def opts():
        return {"mod": v_mod.get(), "ses": v_ses.get(), "kisayol": v_kis.get(), "telegram": v_tg.get(),
                "token": v_token.get().strip(), "chat_id": v_chat.get().strip(),
                "karne": v_karne.get() and v_tg.get(),
                "reels": v_reels.get() and v_tg.get() and ffmpeg_ok(), "settings": v_set.get(),
                "looks": {g: dict(LOOKS)[v.get()] for g, v in looks.items()}}

    def do_install():
        if v_tg.get() and not (v_token.get().strip() and v_chat.get().strip()):
            messagebox.showinfo("Clawd", "Telegram için token ve chat id gerekiyor (ya da Telegram'ı kapat).")
            return
        lines = []
        def say(t):
            lines.append("• " + t); status.configure(text="\n".join(lines[-4:])); root.update()
        try:
            exe = install(v_where.get(), res, opts(), say)
        except Exception as ex:
            messagebox.showerror("Clawd", f"Kurulum yarıda kaldı:\n{ex}")
            return
        say("Hazır! Clawd başlıyor. Claude'da yeni bir mesaj yazınca Clawd'u belirir.")
        if not testing:
            subprocess.Popen([exe, "--ac"], creationflags=0x08000000)
        root.after(2500, root.destroy)

    def do_remove():
        if not messagebox.askyesno("Clawd", "Clawd'un hook'ları, kısayolu ve gece görevi kaldırılsın mı?"):
            return
        wipe = messagebox.askyesno("Clawd", "Clawd'un kendi klasörü de silinsin mi?\n(" + data_dir + ")")
        uninstall(data_dir, wipe)
        messagebox.showinfo("Clawd", "Kaldırıldı.")
        root.destroy()

    b = tk.Frame(root, bg=CREAM); b.pack(fill="x", pady=14, **pad)
    st = dict(relief="flat", font=("Segoe UI", 10, "bold"), padx=14, pady=6, cursor="hand2")
    tk.Button(b, text="Ayarları güncelle" if installed else "Kur ve başlat", command=do_install, bg=ORANGE, fg="white",
              activebackground="#c4664a", **st).pack(side="right")
    tk.Button(b, text="Vazgeç", command=root.destroy, bg="#f1dfcd", **st).pack(side="right", padx=8)
    tk.Button(b, text="☕ Buy Me a Coffee", command=lambda: webbrowser.open("https://buymeacoffee.com/bykyo"),
              bg="#ffdd00", fg="#1d1d1f", activebackground="#f2cf00", **st).pack(side="left")
    if installed:
        tk.Button(b, text="Kaldır", command=do_remove, bg="#f1dfcd", **st).pack(side="left", padx=(8, 0))
    if "--otomatik" in sys.argv:      # test: press "Kur" with the defaults
        root.after(300, do_install)
    root.mainloop()
