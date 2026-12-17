"""Install CodexTimer5h for the current macOS or Linux desktop user."""

import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

NAME = "CodexTimer5h"
LABEL = "com.github.zoxknez.CodexTimer5h"
SOURCE = Path(__file__).resolve().parent / "src"


def launch_agent(args, path):
    return plistlib.dumps(
        {
            "Label": LABEL,
            "ProgramArguments": args,
            "EnvironmentVariables": {"PATH": path},
            "RunAtLoad": True,
            "KeepAlive": {"SuccessfulExit": False},
            "ThrottleInterval": 60,
        }
    )


def unit_quote(text):
    if any(c in text for c in "\r\n\0"):
        raise ValueError("Invalid path")
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%") + '"'


def systemd_unit(args, path):
    command = " ".join(unit_quote(arg.replace("$", "$$")) for arg in args)
    return f"""[Unit]
Description=CodexTimer5h quota monitor
After=graphical-session-pre.target
PartOf=graphical-session.target

[Service]
Type=simple
Environment={unit_quote("PATH=" + path)}
ExecStart={command}
Restart=on-failure
RestartSec=60
UMask=0077

[Install]
WantedBy=graphical-session.target
"""


def run(*args):
    subprocess.run(args, check=True)


def main():
    if sys.platform not in ("linux", "darwin") or sys.version_info < (3, 10):
        raise SystemExit(
            "Use Python 3.10+ on macOS or Linux. On Windows use Install.ps1."
        )
    if os.geteuid() == 0:
        raise SystemExit("Run this as your regular desktop user.")
    os.umask(0o077)
    home = Path.home()
    mac = sys.platform == "darwin"
    root = home / ("Library/Application Support" if mac else ".local/share") / NAME
    if sys.argv[1:] == ["--panel"]:
        run(sys.executable, "-I", str(root / "panel.pyw"))
        return
    if sys.argv[1:]:
        raise SystemExit("Usage: python3 install.py [--panel]")
    run(sys.executable, "-I", "-c", "import tkinter")
    if not shutil.which("codex"):
        raise SystemExit(
            "Install Codex CLI and sign in with your ChatGPT Plus account."
        )
    if mac:
        destination = home / "Library/LaunchAgents" / (LABEL + ".plist")
    else:
        run("systemctl", "--user", "is-active", "--quiet", "graphical-session.target")
        destination = home / ".config/systemd/user" / (NAME + ".service")
    if root.exists() or destination.exists():
        raise SystemExit("An installation already exists. See docs/guide.md.")
    root.mkdir(mode=0o700, parents=True)
    for file in ("timer.py", "panel.pyw", "timer.ico"):
        shutil.copyfile(SOURCE / file, root / file)
    args = [sys.executable, "-I", str(root / "timer.py")]
    run(*args, "--setup")
    path = os.pathsep.join(p for p in os.get_exec_path() if os.path.isabs(p))
    destination.parent.mkdir(parents=True, exist_ok=True)
    if mac:
        with destination.open("xb") as stream:
            stream.write(launch_agent(args, path))
        run("launchctl", "bootstrap", f"gui/{os.getuid()}", str(destination))
    else:
        with destination.open("x", encoding="utf8") as stream:
            stream.write(systemd_unit(args, path))
        run("systemctl", "--user", "daemon-reload")
        run("systemctl", "--user", "enable", "--now", destination.name)
    print(f"Installed in {root}. Open the panel with python3 install.py --panel.")


if __name__ == "__main__":
    main()
