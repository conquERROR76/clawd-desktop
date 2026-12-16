# Builds the shareable Clawd.exe (one file, with the setup screen inside).
#   python -I launcher\paketle.py     ->  clawd\paylas\Clawd.exe
# 1) the hook as a small folder program (fast start, called on every tool use)
# 2) that folder zipped and packed, with the memory-film frames and the logo,
#    into a single Clawd.exe together with clawd.py and kurulum.py
import os, sys, shutil, subprocess, zipfile, glob

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
BUILD = os.path.join(SRC, "build")
OUT = os.path.join(SRC, "paylas")
PI = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN"]


def run(args):
    print(">", " ".join(a if " " not in a else f'"{a}"' for a in args[2:8]), "...")
    subprocess.run(args, check=True, cwd=SRC)


shutil.rmtree(BUILD, ignore_errors=True)
os.makedirs(BUILD)
run(PI + ["--onedir", "--windowed", "--name", "clawd_hook", "--distpath", os.path.join(BUILD, "dist"),
          "--workpath", os.path.join(BUILD, "work_hook"), "--specpath", BUILD, os.path.join(SRC, "hook.py")])
hook_zip = os.path.join(BUILD, "hook.zip")
with zipfile.ZipFile(hook_zip, "w", zipfile.ZIP_DEFLATED) as z:
    root = os.path.join(BUILD, "dist")
    for folder, _, files in os.walk(os.path.join(root, "clawd_hook")):
        for f in files:
            full = os.path.join(folder, f)
            z.write(full, os.path.relpath(full, root))
frames = sorted(glob.glob(os.path.join(SRC, "ani", "bulut_*.png")))
assert frames, "ani\\bulut_*.png yok: önce Clawd'u bir kez çalıştır ya da make_cloud_frames()"
data = [f"{hook_zip};.", f"{os.path.join(HERE, 'clawd_256.png')};.", f"{os.path.join(HERE, 'clawd.ico')};."] + [f"{f};ani" for f in frames]
args = PI + ["--onefile", "--windowed", "--name", "Clawd", "--icon", os.path.join(HERE, "clawd.ico"),
             "--distpath", OUT, "--workpath", os.path.join(BUILD, "work_main"), "--specpath", BUILD,
             "--paths", SRC, "--hidden-import", "kurulum", "--hidden-import", "clawd"]
for d in data:
    args += ["--add-data", d]
run(args + [os.path.join(SRC, "clawd.py")])
exe = os.path.join(OUT, "Clawd.exe")
print("hazır:", exe, f"{os.path.getsize(exe) / 1024 / 1024:.1f} MB")
