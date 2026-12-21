# Clawd observer hook. Reads the hook JSON on stdin and writes a tiny state
# file per session to durum/<session_id>.json. It stores only: category,
# event, time, cwd, label. Never command text or file contents.
# Always exits 0 and prints nothing.
import time
T0 = time.time()  # taken first: async hooks may finish out of order
import sys, json, os

if getattr(sys, "frozen", False):       # packaged hook (clawd_hook.exe): data lives in %LOCALAPPDATA%\Clawd
    HERE = os.environ.get("CLAWD_VERI") or os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "Clawd")
else:
    HERE = os.path.dirname(os.path.abspath(__file__))
DURUM = os.path.join(HERE, "durum")

VIDEO_MCP = ("filmcraft", "premiere", "davinci", "effectcraft", "after-effects", "after_effects")
IMAGE_MCP = ("photocraft", "photoshop", "vectorcraft", "illustrator", "lightcraft")
AUDIO_MCP = ("earshot", "soundcraft", "elevenlabs")
SEARCH_MCP = ("exa", "claude-in-chrome", "claude_browser", "apify")
VIDEO_CMD = ("ffmpeg", "ffprobe", "filmcraft-cli", "remotion", "hyperframes")
INSTALL_CMD = ("pip install", "pip3 install", "npm install", "npm i ", "npm ci", "pnpm add", "pnpm install",
               "yarn add", "winget install", "choco install", "git clone", "invoke-webrequest", "yt-dlp",
               "curl -o", "curl -l", "--output", "wget ")
PLAN_TOOLS = ("todowrite", "taskcreate", "taskupdate", "tasklist", "enterplanmode", "exitplanmode",
              "mcp__ccd_turn__update_plan")
AGENT_TOOLS = ("agent", "task", "workflow", "sendmessage", "mcp__ccd_session__start_session")
THREED_MCP = ("blender", "cadcraft")
LONG_TURN = 120   # a reply that took this long ends with a celebration


MEMORY_TOOLS = ("search_session_transcripts", "list_events", "get_session", "export_transcript")


def tool_category(name, tin):
    n = name.lower()
    # remembering: reading old conversations or memory notes
    if n.startswith("mcp__ccd_session_mgmt__") and any(k in n for k in MEMORY_TOOLS):
        return "hatirla"
    if n in ("read", "grep", "glob"):
        where = str((tin or {}).get("file_path") or (tin or {}).get("path") or "").lower().replace("\\", "/")
        if "/.claude/projects/" in where:
            return "hatirla"
    if n in ("edit", "write", "notebookedit", "multiedit"):
        return "kod"
    if n in ("read", "grep", "glob"):
        return "okuma"
    if n in ("websearch", "webfetch"):
        return "arama"
    if n == "askuserquestion":
        return "onay"
    if n in PLAN_TOOLS:
        return "plan"
    if n in AGENT_TOOLS:
        return "ajan"
    if n in ("bash", "powershell"):
        cmd = str((tin or {}).get("command", "")).lower().replace("\\", "/")
        if "gonder.py" in cmd or "telegram" in cmd:
            return "telegram"
        if any(w in cmd for w in VIDEO_CMD):
            return "video"
        if any(w in cmd for w in INSTALL_CMD):
            return "kurulum"
        return "calisma"
    if n.startswith("mcp__"):
        if any(k in n for k in THREED_MCP) or "3d" in n:
            return "3d"
        if "higgsfield" in n:
            if "audio" in n or "voice" in n:
                return "ses"
            return "video" if "video" in n else "gorsel"
        if "elevenlabs" in n and ("image" in n or "video" in n):
            return "video" if "video" in n else "gorsel"
        if any(k in n for k in VIDEO_MCP):
            return "video"
        if any(k in n for k in IMAGE_MCP):
            return "gorsel"
        if any(k in n for k in AUDIO_MCP):
            return "ses"
        if any(k in n for k in SEARCH_MCP):
            return "arama"
    return "calisma"


def first_words(text, n=5):
    words = str(text).replace("\n", " ").split()
    s = " ".join(words[:n])
    return s[:40]


def main():
    try:
        if sys.stdin is None:
            return
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    except Exception:
        return
    sid = str(data.get("session_id") or "")
    if not sid or any(c in sid for c in "/\\:."):
        return
    ev = data.get("hook_event_name", "")
    path = os.path.join(DURUM, sid + ".json")

    old = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            old = json.load(f)
    except Exception:
        pass

    # An async hook that started earlier than the one already written loses.
    if old.get("zaman", 0) > T0:
        return

    cat = None
    tool = ""
    if ev == "SessionStart":
        cat = "bosta"
    elif ev == "UserPromptSubmit":
        cat = "dusun"
    elif ev == "PreToolUse":
        tool = data.get("tool_name", "")
        cat = tool_category(tool, data.get("tool_input"))
    elif ev == "PostToolUse":
        tool = data.get("tool_name", "")
        cat = tool_category(tool, data.get("tool_input"))
        if cat == "onay":
            cat = "calisma"
    elif ev == "PostToolUseFailure":
        cat = "hata"
        tool = data.get("tool_name", "")
    elif ev in ("Notification", "PermissionRequest"):
        if ev == "Notification" and data.get("notification_type") == "idle_prompt":
            # Claude is just waiting for the next prompt: keep the idle state.
            cat = old.get("kategori", "bosta")
        else:
            cat = "onay"
    elif ev == "Stop":
        long_turn = T0 - old.get("tur_baslangic", T0) >= LONG_TURN
        cat = "kutlama" if long_turn and old.get("kategori") not in ("hata", "onay") else "bosta"
    elif ev == "PreCompact":
        cat = "sikistirma"
    elif ev == "SessionEnd":
        cat = "cikis"
    else:
        return

    cwd = data.get("cwd") or old.get("cwd", "")
    label = old.get("etiket", "")
    if not label and ev == "UserPromptSubmit":
        label = first_words(data.get("prompt", ""))

    now = T0
    state = {
        "kategori": cat,
        "olay": ev,
        "arac": tool[:60],
        "zaman": now,
        "baslangic": old.get("baslangic", now),
        "cwd": cwd,
        "etiket": label,
        "transcript": data.get("transcript_path") or old.get("transcript", ""),
        "tur_baslangic": now if ev == "UserPromptSubmit" else old.get("tur_baslangic", now),
    }
    os.makedirs(DURUM, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    os.replace(tmp, path)

    # One line per event for the end-of-day report card: time, session, category.
    try:
        folder = os.path.join(HERE, "gunluk")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, time.strftime("%Y-%m-%d", time.localtime(T0)) + ".jsonl"), "a",
                  encoding="utf-8") as f:
            f.write(json.dumps({"t": round(T0, 1), "s": sid, "k": cat}) + "\n")
    except Exception:
        pass


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
