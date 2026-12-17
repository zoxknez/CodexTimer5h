import ctypes
import json
import os
import subprocess
import sys
import time
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAUSE = ROOT / "paused"
MUTE = ROOT / "muted"
REPO = "https://github.com/zoxknez/CodexTimer5h"
if os.name == "nt":
    ctypes.windll.user32.SetProcessDPIAware()
FONT = (
    "Segoe UI"
    if os.name == "nt"
    else "Helvetica"
    if sys.platform == "darwin"
    else "DejaVu Sans"
)


def open_log():
    path = ROOT / "timer.log"
    if not path.is_file():
        return
    if os.name == "nt":
        os.startfile(path)
    else:
        subprocess.Popen(
            ["open" if sys.platform == "darwin" else "xdg-open", str(path)]
        )


app = tk.Tk()
app.withdraw()
app.title("CodexTimer5h")
app.resizable(False, False)
if os.name == "nt" and (ROOT / "timer.ico").is_file():
    app.iconbitmap(str(ROOT / "timer.ico"))
bg, fg, soft, accent = "#101A27", "#F3F6FA", "#ACBCCF", "#6FE3BF"
app.configure(bg=bg)
scale = app.winfo_fpixels("1i") / 96


def px(n):
    return round(n * scale)


def frame(p):
    f = tk.Frame(p, bg=bg)
    f.pack(fill="x")
    return f


def label(p, t="", size=11, color=fg, bold=False, **args):
    q = tk.Label(
        p,
        text=t,
        font=(FONT, size, "bold" if bold else "normal"),
        bg=bg,
        fg=color,
        anchor="w",
        bd=0,
        padx=0,
        pady=0,
    )
    q.pack(**(args or {"fill": "x"}))
    return q


def toggle(path):
    if path.exists():
        path.unlink()
    else:
        path.touch()
    refresh(False)


def button(p, cmd, primary=False):
    a = accent if primary else "#223448"
    b = tk.Button(
        p,
        text="",
        font=(FONT, 10, "bold"),
        fg=bg if primary else fg,
        bg=a,
        activebackground="#B6F6DC" if primary else "#334D69",
        activeforeground=bg if primary else fg,
        command=cmd,
        relief="flat",
        cursor="hand2",
        padx=px(14),
        pady=px(7),
        bd=0,
        highlightthickness=0,
    )
    return b


box = tk.Frame(app, bg=bg)
box.pack(padx=px(26), pady=px(23))
head = frame(box)
label(head, "CodexTimer5h", 15, fg, True, side="left")
status = label(head, "", 10, accent, True, side="right")
label(
    box,
    "Time until your five-hour reset",
    11,
    soft,
    False,
    anchor="w",
    pady=(px(24), 0),
)
clock = label(box, "--:--:--", 34, fg, True)
stamp = label(box, "", 11, accent)
bars = []
for title, c in [("Five-hour allowance", "#6FE3BF"), ("Weekly allowance", "#8FB4FF")]:
    row = frame(box)
    label(row, title, 11, fg, False, side="left", pady=(px(18), px(7)))
    val = label(row, "", 11, fg, True, side="right", pady=(px(18), px(7)))
    bar = tk.Canvas(
        box, bg="#2A394B", height=px(7), width=px(410), bd=0, highlightthickness=0
    )
    bar.pack(fill="x")
    fill = bar.create_rectangle(0, 0, 0, px(7), fill=c, outline="")
    bars.append((val, bar, fill))
last = label(box, "", 10, soft, False, anchor="w", pady=(px(20), px(3)))
sent = label(box, "", 10, soft)
notify = tk.BooleanVar()
check = tk.Checkbutton(
    box,
    text="Notify me 10 minutes before reset",
    variable=notify,
    command=lambda: toggle(MUTE),
    font=(FONT, 10),
    fg=fg,
    bg=bg,
    activebackground=bg,
    activeforeground=accent,
    selectcolor=bg,
    anchor="w",
    cursor="hand2",
    highlightthickness=0,
    bd=0,
    padx=px(4),
)
check.pack(fill="x", pady=px(17))
foot = frame(box)
pause = button(foot, lambda: toggle(PAUSE), True)
pause.pack(side="left")
log = button(foot, open_log)
log.configure(text="Open log")
log.pack(side="right")
repo = label(
    box,
    "github.com/zoxknez/CodexTimer5h  ↗",
    10,
    soft,
    False,
    anchor="w",
    pady=(px(18), 0),
)
repo.configure(cursor="hand2", takefocus=True)
repo.bind("<Enter>", lambda _: repo.configure(fg=accent))
repo.bind("<Leave>", lambda _: repo.configure(fg=soft))
for event in ("<Button-1>", "<Return>", "<space>"):
    repo.bind(event, lambda _: webbrowser.open(REPO))


def fmt(t):
    return datetime.fromtimestamp(t).strftime("%b %d at %H:%M:%S")


def refresh(again=True):
    try:
        s = json.loads((ROOT / "state.json").read_text(encoding="utf8"))
        off = PAUSE.exists()
        notify.set(not MUTE.exists())
        now = int(time.time())
        stale = now - s["checked"] > 155
        title = (
            "Paused"
            if off
            else "Data out of date"
            if stale and s["checked"] >= s.get("error_at", 0)
            else s["status"]
        )
        status.configure(
            text=title,
            fg="#FBC688"
            if off or stale or title not in ("Waiting for reset", "Ready")
            else accent,
        )
        pause.configure(text="Resume" if off else "Pause")
        until = s.get("until") or 0
        left = until - now
        h, r = divmod(max(0, left), 3600)
        m, sec = divmod(r, 60)
        clock.configure(text=f"{h:02d}:{m:02d}:{sec:02d}" if left > 0 else "--:--:--")
        prefix = "Resets" if s.get("used") else "Estimated reset"
        stamp.configure(
            text=f"{prefix} {fmt(until)}"
            if left > 0
            else "Waiting for reset information"
        )
        for (label_, bar, fill), k in zip(bars, ("used", "weekly"), strict=False):
            v = 100 - s[k]
            label_.configure(text=f"{v:g}% remaining")
            bar.coords(fill, 0, 0, max(px(410), bar.winfo_width()) * v / 100, px(7))
        last.configure(text="Last checked " + fmt(s["checked"]))
        sent.configure(
            text=("Request " + fmt(s["attempt"]) + "  ·  " + s["result"])
            if s.get("attempt")
            else "No automatic requests yet."
        )
    except (OSError, ValueError, KeyError):
        status.configure(text="Waiting for data")
    if again:
        app.after(1000, refresh)


refresh()
if "--check" in sys.argv:
    app.update_idletasks()
    print(
        status["text"],
        clock["text"],
        last["text"],
        app.winfo_reqwidth(),
        app.winfo_reqheight(),
    )
    assert bars[0][0]["text"] and repo["text"].startswith("github.com/")
    app.destroy()
else:
    app.update_idletasks()
    x = (app.winfo_screenwidth() - app.winfo_reqwidth()) // 2
    y = (app.winfo_screenheight() - app.winfo_reqheight()) // 2
    app.geometry(f"+{max(0, x)}+{max(0, y)}")
    app.deiconify()
    app.mainloop()
