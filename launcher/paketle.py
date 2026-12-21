# Builds the shareable Clawd_Desktop_v1_Windows.exe (one file, with setup wizard + Claude Code mod inside).
#   python -I launcher\paketle.py     ->  paylas\Clawd_Desktop_v1_Windows.exe
import glob
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
BUILD = SRC / "build"
OUT = SRC / "paylas"
PI = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN"]
EXCLUDES = [
    "numpy", "scipy", "pandas", "matplotlib", "PIL", "torch", "nvidia",
    "faster_whisper", "ctranslate2", "onnxruntime", "av", "cv2",
    "aiohttp", "cryptography", "lxml", "yaml", "setuptools", "pydantic",
    "huggingface_hub", "tokenizers", "winrt", "serial", "esptool", "platformio",
]


def _ex_flags():
    out = []
    for m in EXCLUDES:
        out += ["--exclude-module", m]
    return out


def _zip_dir(src_dir: Path, root_base: Path, out_zip: Path, skip_dirs: set[str] | None = None) -> None:
    skip = skip_dirs or set()
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, dirs, files in os.walk(src_dir):
            dirs[:] = [d for d in dirs if d not in skip]
            for f in files:
                full = Path(folder) / f
                z.write(full, full.relative_to(root_base))


def main() -> None:
    shutil.rmtree(BUILD, ignore_errors=True)
    BUILD.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    ex = _ex_flags()

    subprocess.run(
        PI + [
            "--onedir", "--windowed", "--name", "clawd_hook",
            "--distpath", str(BUILD / "dist"),
            "--workpath", str(BUILD / "work_hook"),
            "--specpath", str(BUILD),
        ] + ex + ["--exclude-module", "tkinter", str(SRC / "hook.py")],
        check=True,
        cwd=str(SRC),
    )

    hook_zip = BUILD / "hook.zip"
    _zip_dir(BUILD / "dist" / "clawd_hook", BUILD / "dist", hook_zip)

    mod_zip = BUILD / "mod.zip"
    mod_src = SRC / "mod" / "clawd"
    assert mod_src.is_dir(), "mod\\clawd klasörü bulunamadı"
    _zip_dir(mod_src, SRC / "mod", mod_zip, skip_dirs={"__pycache__", "tests", "node_modules"})

    frames = sorted(glob.glob(str(SRC / "ani" / "bulut_*.png")))
    assert frames, "ani\\bulut_*.png yok"
    data = [
        f"{hook_zip};.",
        f"{mod_zip};.",
        f"{HERE / 'clawd_256.png'};.",
        f"{HERE / 'clawd.ico'};.",
    ] + [f"{f};ani" for f in frames]

    args = (
        PI + [
            "--onefile", "--windowed", "--name", "Clawd_Desktop_v1_Windows",
            "--icon", str(HERE / "clawd.ico"),
            "--distpath", str(OUT),
            "--workpath", str(BUILD / "work_main"),
            "--specpath", str(BUILD),
            "--paths", str(SRC),
            "--hidden-import", "kurulum",
            "--hidden-import", "clawd",
        ] + ex
    )
    for d in data:
        args += ["--add-data", d]

    subprocess.run(args + [str(SRC / "clawd.py")], check=True, cwd=str(SRC))
    exe = OUT / "Clawd_Desktop_v1_Windows.exe"
    print("hazır:", exe, f"{exe.stat().st_size / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    main()
