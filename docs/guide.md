# CodexTimer5h user guide

[Project home](../README.md) · [Full build prompt](../PROMPT.md)

## Daily use

On Windows, open the **CodexTimer5h** desktop shortcut. On macOS or Linux, run `python3 install.py --panel` from the source folder. Closing the panel leaves the monitor running.

| Control | What it does |
| --- | --- |
| Pause | Stops new checks, reminders and requests. An in-flight request may finish. |
| Resume | Checks the account again and resumes monitoring. |
| Notify me 10 minutes before reset | Enables one reminder in the last ten minutes of a window. |
| Open log | Opens a rotating local log of monitor events. |
| Repository link | Opens the project on GitHub in your browser. |

The two bars show the percentages **remaining**. The countdown uses the computer's local time. **Estimated reset** means the monitor has a local estimate and cannot yet confirm consumption from the reported percentage. Check the Usage panel in ChatGPT for the service's latest reset time.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Data out of date | Verify connectivity, the background job and the last log entry. |
| Check your Plus account | Sign back in to the same supported Plus account used at installation. |
| Check Codex installation | Verify the desktop app on Windows or the Codex CLI path on macOS and Linux. |
| Luna unavailable | The client did not list GPT-6 Luna. The monitor skips the request. |
| Allowance unavailable | Check both usage periods and account restrictions. |
| Check failed | Confirm the Codex version supports the required fields and both usage windows. |
| Unconfirmed | The client did not confirm an OK reply. Wait for the next eligible period to avoid duplicate usage. |
| No reminder | Check notification permissions, focus mode, the reminder setting and whether the machine was awake. |

After a failed first installation, check the directory and login job below before retrying. Installers refuse to overwrite an existing installation. If the app has already sent a request, keep its state until the current window ends.

## Local files

The installed folder contains the program, the account ID's SHA-256 fingerprint, usage percentages, reset and attempt times, a lock, optional pause and mute markers and rotating logs. The monitor uses the existing Codex login. Do not share the installed folder. Share the source repository.

| System | Installation folder | Startup job |
| --- | --- | --- |
| Windows | `%LOCALAPPDATA%\CodexTimer5h` | Task Scheduler → CodexTimer5h |
| macOS | `~/Library/Application Support/CodexTimer5h` | `~/Library/LaunchAgents/com.github.zoxknez.CodexTimer5h.plist` |
| Linux | `~/.local/share/CodexTimer5h` | `~/.config/systemd/user/CodexTimer5h.service` |

## Remove the application

Pause monitoring and close the panel first. Only delete the installation folder for your system after stopping the background process. Removing the folder also deletes the local history and duplicate-request guard.

### Windows

In Task Scheduler Library, disable **CodexTimer5h**, end it if running and delete the task. Remove the **CodexTimer5h** desktop shortcut and the installation folder listed above.

### macOS

Unload the login agent.

```sh
launchctl bootout "gui/$(id -u)" "$HOME/Library/LaunchAgents/com.github.zoxknez.CodexTimer5h.plist"
```

Remove that plist file and the installation folder using Finder.

### Linux

Disable and stop the user service.

```sh
systemctl --user disable --now CodexTimer5h.service
```

Remove the service file and the installation folder listed above. Run `systemctl --user daemon-reload` to refresh the service list.
