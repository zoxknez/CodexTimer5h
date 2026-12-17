# CodexTimer5h

[![Offline tests](https://img.shields.io/badge/offline_tests-22-28665a)](#development)
![Python 3.10 or later](https://img.shields.io/badge/Python-3.10%2B-3776AB)

A desktop countdown for your five-hour Codex allowance. See how much usage you have left, get a reminder before reset and let a small GPT-6 Luna request start the next window.

**[Copy the full build prompt for your operating system](PROMPT.md)** · [Install](#install) · [Controls and removal](docs/guide.md)

<img align="right" src="docs/panel.png" width="340" alt="CodexTimer5h with sample data showing 9 minutes 21 seconds until reset, 87% of five-hour and 62% of weekly usage remaining">

## How it works

Suppose the monitor sends its first request at **08:00**. You sit down at **12:50**. If the reported reset is **13:00**, you have ten minutes to use the remaining allowance before the next window.

The monitor reads your limits about once a minute. When it detects an eligible full allowance, it asks Luna to reply with `OK`. It records the attempt before sending so a restart or a rounded percentage won't immediately trigger another request.

**Installing starts automatic requests.** Each one uses some of your five-hour and weekly allowance. The weekly cap still applies. Unused capacity does not roll over. See [OpenAI's explanation of usage windows](https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-chatgpt-and-codex).

<br clear="right">

## Install

Download the [source ZIP](https://github.com/zoxknez/CodexTimer5h/archive/refs/heads/main.zip) and extract it, or clone the repository. Run the commands from the project folder as your regular desktop user.

You need **Python 3.10+ with Tkinter**, a compatible Codex client signed into **ChatGPT Plus**, five-hour and weekly Codex limits, and access to `gpt-6-luna`. The app uses the [Codex App Server](https://developers.openai.com/codex/app-server/) and the existing subscription sign-in. No separate API key or Python packages are required for the monitor.

### Windows

Install the Codex desktop app and ensure `python.exe` and `pythonw.exe` are available. In PowerShell, run

```powershell
.\Install.ps1
```

Open **CodexTimer5h** from your desktop. To check the installation later, run `.\Install.ps1 -Check`.

### macOS and Linux desktops · experimental

Make sure `codex` is on your PATH and signed in. Linux requires a systemd user session with an active `graphical-session.target`. Install `notify-send` for Linux reminders.

```sh
python3 install.py
python3 install.py --panel
```

The first command installs a per-user login job. Use the second to reopen the panel. Windows has been tested with a live account. The macOS and Linux installers need live desktop testing. The automated tests use simulated limits.

## Before you leave it running

- Keep one monitor running per account. State is local to each installation.
- The computer must be awake, signed in and online. A missed reset is checked after wake.
- A full percentage can be rounded. A tiny manual request made on another device may be indistinguishable from no usage.
- An unconfirmed request is held until the next eligible window. Check the panel or log if the countdown looks wrong.
- The app skips requests when ordinary usage is unavailable or the weekly limit is exhausted. It cannot control account-level billing or concurrent activity. Review your [credit settings](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business) before enabling unattended use.

## Development

```sh
python -B -m unittest discover -s src -v
```

The tests run offline with temporary state and mocked model calls. Maintainers can run the [three-platform test workflow](https://github.com/zoxknez/CodexTimer5h/actions/workflows/tests.yml) manually when GitHub Actions is available. The monitor lives in [src/timer.py](src/timer.py) and the panel in [src/panel.pyw](src/panel.pyw). The optional [icon generator](tools/icon.py) uses Pillow. The repository includes the generated icon.

Independent community project. OpenAI does not maintain or endorse it.
