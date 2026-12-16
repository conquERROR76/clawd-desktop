# Sends one Clawd photo (alert, report card) or video (night reel) to Telegram with its own text.
# Uses telegram_bildirim/gonder.py's helpers, so the bot setup is shared and
# the token is never read or printed here.
#   python -I tg.py <photo.png> --metin "text" [--dene]
import os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG = HERE / "tg.log"
for _cand in (
    HERE.parent / "telegram_bildirim",
    Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop" / "claudelocal" / "telegram_bildirim",
    Path(r"C:\isler\telegram_bildirim"),
):
    if (_cand / "gonder.py").is_file():
        sys.path.insert(0, str(_cand))
        break


VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}


def video_info(path):
    """width, height, duration: without them Telegram may show a vertical reel square."""
    import subprocess, json
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", str(path)],
                           capture_output=True, text=True, creationflags=0x08000000)
        d = json.loads(r.stdout)
        st = d["streams"][0]
        return {"width": str(st["width"]), "height": str(st["height"]),
                "duration": str(int(round(float(d["format"]["duration"]))))}
    except Exception:
        return {}


def log(status, png, text):
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{status}\t{png.name}\t{text.splitlines()[0][:90]}\n")


def main():
    args = sys.argv[1:]
    png = Path(args[0]).resolve()
    text = args[args.index("--metin") + 1] if "--metin" in args else png.stem
    if "--dene" in args:
        log("dene", png, text)
        return
    try:
        import gonder
        token, chat = gonder.load_secret()
        fields = {"chat_id": chat, "caption": text[:1024]}
        if png.suffix.lower() in VIDEO:
            # a video must go as a video, or Telegram shows only its first frame as a photo
            fields.update(video_info(png))
            fields["supports_streaming"] = "true"
            res = gonder.call(token, "sendVideo", fields, {"video": png})
        else:
            res = gonder.call(token, "sendPhoto", fields, {"photo": png})
        kind = "video" if "video" in (res or {}).get("result", {}) else "foto"
        log(f"gönderildi ({kind})", png, text)
    except SystemExit as ex:          # gonder.load_secret exits when Telegram is not set up
        log(f"kurulu değil: {ex}", png, text)
    except Exception as ex:
        log(f"HATA {ex}", png, text)


if __name__ == "__main__":
    main()
