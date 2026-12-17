"""CodexTimer5h background monitor. Requires Python 3.10 or newer."""

import hashlib
import json
import logging
import os
import queue
import shutil
import subprocess as sp
import sys
import threading
import time
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EMPTY = ROOT / "empty"
WINDOWS = os.name == "nt"
PS = (
    Path(os.environ.get("SystemRoot", ""))
    / "System32/WindowsPowerShell/v1.0/powershell.exe"
)
MODEL = "gpt-6-luna"
ENV = {
    k: v
    for k, v in os.environ.items()
    if not k.upper().startswith(("OPENAI_", "CODEX_"))
}
HIDE = {
    "creationflags": getattr(sp, "CREATE_NO_WINDOW", 0),
    "env": ENV,
    "cwd": EMPTY,
    "stderr": sp.DEVNULL,
}
log = logging.getLogger("timer").info


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))


def save(name, data):
    path = ROOT / name
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    os.replace(tmp, path)


def locate():
    if not WINDOWS:
        exe = shutil.which("codex", path=ENV.get("PATH"))
        if not exe:
            raise FileNotFoundError("Install Codex CLI and add it to PATH.")
        return Path(exe).absolute()
    cmd = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; (Get-AppxPackage -Name OpenAI.Codex).InstallLocation"
    s = sp.check_output(
        [PS, "-NoProfile", "-NonInteractive", "-Command", cmd], timeout=15, **HIDE
    )
    base = Path(s.decode("utf-8-sig").strip())
    exe = base / "app/resources/codex.exe"
    if not base.is_absolute() or not exe.is_file():
        raise FileNotFoundError("Codex")
    return exe


class Server:
    def start(self):
        self.exe = locate()
        self.started = time.monotonic()
        self.pipe = sp.Popen(
            [
                self.exe,
                "app-server",
                "--stdio",
                "--disable",
                "apps",
                "--disable",
                "plugins",
                "--disable",
                "hooks",
            ],
            stdin=sp.PIPE,
            stdout=sp.PIPE,
            **HIDE,
        )
        self.q = queue.Queue()
        self.n = 0
        threading.Thread(
            target=self.pump, args=(self.pipe.stdout, self.q), daemon=True
        ).start()
        self.rpc(
            "initialize", {"clientInfo": {"name": "CodexTimer5h", "version": "1.0"}}
        )
        self.pipe.stdin.write(b'{"method":"initialized","params":{}}\n')
        self.pipe.stdin.flush()
        a = self.rpc("account/read").get("account") or {}
        if a.get("type") != "chatgpt" or a.get("planType") != "plus":
            raise PermissionError("account")

    @staticmethod
    def pump(stream, q):
        try:
            for line in stream:
                m = json.loads(line)
                if "id" in m and "method" not in m:
                    q.put(m)
        finally:
            q.put(None)

    def rpc(self, method, params=None):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}}
        self.pipe.stdin.write((json.dumps(msg) + "\n").encode())
        self.pipe.stdin.flush()
        m = self.q.get(timeout=25)
        if not m or m.get("id") != self.n or "error" in m:
            raise ConnectionError(method)
        return m["result"]

    def close(self):
        if getattr(self, "pipe", None):
            p, self.pipe = self.pipe, None
            try:
                p.stdin.close()
                p.wait(timeout=4)
            except (OSError, sp.TimeoutExpired):
                p.kill()
                p.wait(timeout=5)


def identity(data):
    ident = data.get("accountId")
    if not isinstance(ident, str) or not ident:
        raise PermissionError("account")
    return hashlib.sha256(ident.encode()).hexdigest()


def decode(data, expected):
    if identity(data) != expected:
        raise PermissionError("account")
    b = (data.get("rateLimitsByLimitId") or {}).get("codex") or data["rateLimits"]
    if b.get("limitId") != "codex" or b.get("planType") != "plus":
        raise PermissionError("plan")
    windows = {
        x["windowDurationMins"]: x
        for x in (b["primary"], b["secondary"])
        if isinstance(x, dict)
    }
    h, w = windows.get(300), windows.get(10080)
    if not h or not w:
        raise ValueError("window")
    for x in [h, w]:
        if (
            type(x["usedPercent"]) not in (int, float)
            or not 0 <= x["usedPercent"] <= 100
        ):
            raise ValueError("percentage")
    end = h["resetsAt"]
    if (end is None and h["usedPercent"] > 0) or (
        end is not None and (type(end) is not int or not 0 < end < 32503680000)
    ):
        raise ValueError("reset")
    return {
        "used": h["usedPercent"],
        "weekly": w["usedPercent"],
        "end": end,
        "allowed": data.get("ordinaryUsageAllowed") is True
        and not b.get("rateLimitReachedType"),
    }


def send():
    cmd = [
        server.exe,
        "-a",
        "never",
        "exec",
        "--ignore-user-config",
        "--ephemeral",
        "--sandbox",
        "read-only",
        "--skip-git-repo-check",
        "--disable",
        "hooks",
        "--disable",
        "apps",
        "--disable",
        "plugins",
        "--disable",
        "shell_tool",
        "--color",
        "never",
        "-m",
        MODEL,
        "-c",
        'model_reasoning_effort="low"',
        "-c",
        'web_search="disabled"',
        "Reply with only OK. Do not use tools.",
    ]
    ret = sp.run(cmd, check=False, stdin=sp.DEVNULL, stdout=sp.PIPE, timeout=75, **HIDE)
    return ret.returncode == 0 and ret.stdout.strip().rstrip(b".").upper() == b"OK"


def alert(end, left):
    hm = datetime.fromtimestamp(end).strftime("%H:%M")
    message = f"Reset at {hm}. You have {left:g}% of your five-hour allowance left."
    if not WINDOWS:
        if sys.platform == "darwin":
            cmd = [
                "/usr/bin/osascript",
                "-e",
                f'display notification "{message}" with title "CodexTimer5h"',
            ]
        else:
            cmd = ["notify-send", "CodexTimer5h", message]
        sp.Popen(cmd, stdin=sp.DEVNULL, stdout=sp.DEVNULL, **HIDE)
        return
    cmd = (
        """Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $icon=New-Object System.Windows.Forms.NotifyIcon
    $icon.Icon=[Drawing.SystemIcons]::Information
    $icon.Visible=$true
    $icon.ShowBalloonTip(12000,'CodexTimer5h','"""
        + message
        + """',[System.Windows.Forms.ToolTipIcon]::Info)
    Start-Sleep -Seconds 15
    $icon.Dispose()"""
    )
    sp.Popen(
        [PS, "-NoProfile", "-NonInteractive", "-Command", cmd],
        stdin=sp.DEVNULL,
        stdout=sp.DEVNULL,
        **HIDE,
    )


def step(s, data, now):
    if (ROOT / "paused").exists():
        return
    s.update(data, checked=now)
    end = data["end"]
    if data["used"] > 0 and end and end > now:
        s["until"] = end
    guard = s.get("until", 0)
    # A zero reading may still be a rounded value after a successful request.
    if (
        data["used"] == 0
        and now < guard
        and end
        and guard < end <= s.get("attempt", 0) + 18100
    ):
        s["until"] = guard = end
    if not data["allowed"] or data["weekly"] >= 100:
        s["status"] = "Allowance unavailable"
    elif data["used"] > 0 or now < guard:
        s["status"] = "Waiting for reset"
        if (
            0 < guard - now <= 600
            and s.get("alerted") != guard
            and not (ROOT / "muted").exists()
        ):
            s["alerted"] = guard
            save("state.json", s)
            try:
                alert(guard, 100 - data["used"])
                log("Sent reset reminder.")
            except OSError:
                log("Desktop notifications unavailable.")
    else:
        # Record the attempt before sending. A timeout is not proof of non-delivery.
        s.update(
            until=now + 18000,
            attempt=now,
            result="Unconfirmed",
            status="Sending request",
        )
        save("state.json", s)
        try:
            ok = send()
        except (OSError, sp.SubprocessError) as err:
            ok = False
            log("Request unconfirmed (%s).", type(err).__name__)
        s["result"] = "OK" if ok else "Unconfirmed"
        s["status"] = "Waiting for reset" if ok else "Request unconfirmed"
        log("New window request returned %s.", s["result"])
    save("state.json", s)


server = Server()


def sample(expected, fresh=False):
    if (
        fresh
        or not getattr(server, "pipe", None)
        or time.monotonic() - server.started >= 3600
    ):
        server.close()
        server.start()
    return decode(server.rpc("account/rateLimits/read"), expected)


def loop():
    state = read("state.json")
    expected = read("account.json")["key"]
    failures = 0
    last = None
    log("Monitoring started.")
    while True:
        start = time.time()
        try:
            if (ROOT / "paused").exists():
                server.close()
                time.sleep(5)
                continue
            data = sample(expected)
            now = int(time.time())
            if (
                data["used"] == 0
                and now >= state.get("until", 0)
                and data["weekly"] < 100
                and data["allowed"]
            ):
                data = sample(expected, True)
                models = server.rpc("model/list")["data"]
                if not any(m.get("model") == MODEL for m in models):
                    raise LookupError("model")
            before = state.get("attempt")
            step(state, data, int(time.time()))
            if state.get("attempt") != before:
                # Re-read the server's window without triggering another request.
                latest = sample(expected, True)
                state.update(latest, checked=int(time.time()))
                if latest["end"] and latest["end"] > time.time() and latest["used"] > 0:
                    state["until"] = latest["end"]
                save("state.json", state)
            failures = 0
            if state.get("status") != last:
                last = state.get("status")
                log("%s", last)
        except (
            OSError,
            sp.SubprocessError,
            queue.Empty,
            ValueError,
            LookupError,
            TypeError,
            AttributeError,
        ) as e:
            failures += 1
            server.close()
            if failures == 1 or failures % 30 == 0:
                log("Check failed (%s).", type(e).__name__)
            state["status"] = {
                PermissionError: "Check your Plus account",
                LookupError: "Luna unavailable",
                FileNotFoundError: "Check Codex installation",
            }.get(type(e), "Check failed")
            state["error_at"] = int(time.time())
            save("state.json", state)
            last = None
        deadline = start + 60
        # Poll right after the known reset and detect a wake from sleep.
        end = state.get("until", 0)
        if start < end < deadline:
            deadline = end + 2
        while (
            time.time() < deadline
            and time.time() >= start
            and not (ROOT / "paused").exists()
        ):
            time.sleep(max(0, min(3, deadline - time.time())))


def main():
    if not WINDOWS:
        os.umask(0o077)
    EMPTY.mkdir(exist_ok=True)
    with (ROOT / "monitor.lock").open("a+b") as f:
        f.seek(0)
        try:
            if WINDOWS:
                import msvcrt

                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (BlockingIOError, PermissionError) as err:
            raise SystemExit("Another CodexTimer5h monitor holds this lock.") from err
        handler = RotatingFileHandler(
            ROOT / "timer.log", maxBytes=128000, backupCount=1, encoding="utf8"
        )
        logging.basicConfig(
            level=logging.INFO,
            handlers=[handler],
            format="%(asctime)s  %(message)s",
            datefmt="%d.%m.%Y %H:%M:%S",
        )
        try:
            if sys.argv[1:] == ["--setup"]:
                if (ROOT / "account.json").exists() or (ROOT / "state.json").exists():
                    raise FileExistsError()
                server.start()
                res = server.rpc("account/rateLimits/read")
                key = identity(res)
                data = decode(res, key)
                save("account.json", {"key": key})
                save(
                    "state.json",
                    dict(
                        data,
                        checked=int(time.time()),
                        until=(data["end"] or 0) if data["used"] else 0,
                        status="Ready",
                    ),
                )
                print(data)
            elif not sys.argv[1:]:
                loop()
        finally:
            server.close()


if __name__ == "__main__":
    main()
