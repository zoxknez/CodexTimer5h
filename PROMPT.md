# Build CodexTimer5h on your operating system

Copy the entire block into a local coding assistant that can inspect your environment, edit files and run commands. The instructions ask it to install a background process that can use your subscription.

```text
Build, install, configure, test and start a local desktop application called CodexTimer5h on my operating system. Detect the operating system you are running on and adapt the implementation to it. Use English for every interface label, notification, log message, file name and document.

Project name and window title: CodexTimer5h
Reference repository: https://github.com/zoxknez/CodexTimer5h

Show the project name and a clickable link to the reference repository inside the app. Keep the source in a folder named CodexTimer5h. Use per-user locations for installed files and runtime data. Do not publish anything or change my GitHub account.

GOAL

I want the first small request after a five-hour allowance reset to start the next window while I am away. If I sit down shortly before that next reset, I can use whatever remains in the current window and continue after the next one. This does not increase my allowance, carry over unused quota or refill my weekly allowance. Each automatic request consumes some usage.

Before implementing, check the current official OpenAI documentation, the capabilities of the installed Codex client and the actual limits reported by my account. Do not assume every plan has a five-hour window.

1. Detect my environment

- Identify my operating system, version, architecture, desktop environment, available runtimes and supported startup mechanisms.
- Locate the installed Codex application or CLI. Check the exact commands, flags and App Server protocol supported by this version.
- Use my existing ChatGPT subscription sign-in. Never ask for an API key, print authentication tokens or copy a credential store into the project.
- Check that this account has an eligible five-hour allowance. Identify any weekly allowance and verify that ordinary usage is available.
- If the account, plan, client or operating system cannot support a feature safely, keep automatic requests disabled and explain what is missing. Implement any available monitoring features.
- Check for a previous installation. Preserve its settings and duplicate-request safeguards. Do not create a second background monitor.

2. Read usage without calling a model

Use the supported Codex App Server JSON-RPC interface or its official successor. Initialize the session and inspect account/read, account/rateLimits/read and model/list.

Read the relevant limit bucket, usedPercent, windowDurationMins and resetsAt. Identify the five-hour window by its 300-minute duration and the weekly window by its 10,080-minute duration. Check the actual payload rather than assuming the first entry is the right one.

Track used and remaining percentages, the reset timestamp, the duration of each applicable window, ordinary usage availability, the last successful refresh and the last automatic request. Show dates in my local time zone.

Refresh about once a minute and just after a known reset. Use status reads only for polling. Polling must never send a model prompt. Handle sleep, clock changes, network outages and stale responses. Reconnect with bounded retries.

3. Start a new five-hour window

After the previous period ends, check whether the five-hour allowance is full, meaning zero percent used. Confirm that the applicable weekly allowance is available and ordinary subscription usage is allowed. Read fresh account and limit data immediately before sending.

Check whether I have already started the period manually. Use the saved reset time, the previous attempt and any reliable active-window signal. A rounded display of 100% remaining alone is insufficient evidence of a new window.

When a new window is eligible, send one minimal request through the supported local Codex client. Use the lowest-cost available model verified to count against this same allowance. Prefer GPT-6 Luna at the lowest supported reasoning effort when available and appropriate. If the model is unavailable, do not silently switch to a more expensive model.

Use exactly this prompt:

Reply with only OK. Do not use tools.

Use an ephemeral session, an empty working directory, minimal context, a read-only sandbox and no unnecessary tools, hooks, plugins or web search. Set a timeout. Verify the reply and refresh the reported limits. Distinguish a confirmed server reset time from a local estimate.

4. Prevent duplicates and unintended usage

- Attempt at most one automatic request per eligible five-hour period.
- Never send one request per polling interval.
- Skip a period if observed manual activity has already started it.
- Treat a rounded 100% reading after a tiny request as potentially active.
- Atomically persist the attempt before sending. Keep a local JSON record of the relevant window, result and next eligible time.
- Use a single-instance lock. Preserve duplicate protection across application restarts, reboots, sleep and network failures.
- If the client times out or delivery is uncertain, mark the attempt as unconfirmed. Do not retry it in that period.
- Skip sending on missing, malformed, stale or ambiguous data, an unexpected account, a depleted allowance or an unsupported model.
- Never buy credits, enable paid overages, use a separately billed API or redeem a saved reset. Do not change billing or account settings.
- Respect the service's documented limits and terms. Warn me about any billing behavior the client cannot independently control.

5. Build the desktop panel

Create a compact, readable dark interface with a clear hierarchy and accessible controls. Show the following information:

- CodexTimer5h and a clickable project repository link
- Current monitor status and a prominent HH:MM:SS countdown
- Local reset date and time, marked as estimated when appropriate
- Remaining five-hour and weekly percentages with separate progress bars
- Last successful refresh
- Time and outcome of the last automatic request
- A clear warning when data is stale, unavailable or unsupported

Add Pause, Resume, a reminder toggle and Open log. Persist preferences across restarts. Closing the panel must leave the background monitor running. Pausing must prevent new requests.

6. Send desktop reminders

Use the notification mechanism supported by my operating system. Offer one optional reminder during the final ten minutes of a known window. Include the local reset time and the latest remaining percentage.

Example: "Your five-hour allowance resets at 13:00. You have 87% left."

Send at most one reminder for that window. Respect the toggle and operating system notification permissions. A notification failure must not interrupt monitoring.

7. Install and start the application

Choose the native per-user installation directory and login mechanism for my operating system. Examples include Task Scheduler, a LaunchAgent or a systemd user service, depending on the detected environment.

Run quietly without a visible terminal. Start at sign-in, recover from failures, prevent overlapping processes and resume after wake. Keep monitoring independent of the main Codex window when supported. Create an appropriate desktop or application launcher and an icon. Keep CPU, memory, disk and network usage modest. Do not require administrator privileges unless technically necessary.

8. Log events and protect local data

Record startup, detected resets, attempted requests, confirmed or uncertain outcomes, connection errors and reminders. Rotate logs to limit disk usage. Never log authentication tokens, passwords, private conversations or raw account responses. Keep account fingerprints, state files, logs and local settings out of version control.

9. Test before finishing

Use simulated data and mock all model calls during tests. Cover an active period, a fresh allowance, a manual start, percentage rounding, duplicate prevention, a crash during delivery, restart, sleep and wake, exhausted weekly usage, account changes, unavailable models, offline recovery, unconfirmed replies, pause and resume, enabled and muted reminders, malformed responses and missing reset data.

Verify read-only access to my actual limits, background refreshes, the panel controls, the login registration and the single-instance lock. Test the installation on the detected operating system. Do not force a real reset or spend usage just to demonstrate a test. Mark any real-world behavior you could not verify as untested.

10. Deliver a working installation

Create the source files, tests, installation scripts, English README and a short user guide covering operation, troubleshooting, pausing and complete removal on my operating system.

Install and start the application locally when supported. Do not stop at example code. Diagnose errors and complete all supported steps. Respect the permissions of the current environment.

At the end, report the operating system, installed location, launcher, monitor status, next reset time, remaining five-hour and weekly percentages, selected model, test results and any limitations. Clearly separate simulated results from live checks. Keep private account details out of the report.
```
