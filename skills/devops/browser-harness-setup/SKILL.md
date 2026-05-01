---
name: browser-harness-setup
description: Install and bootstrap browser-use/browser-harness, connect it to the user's real Chrome, and verify visible browser control.
---

# Browser Harness Setup

Use this when the user asks to set up `https://github.com/browser-use/browser-harness`, connect browser-harness to their real browser, or verify browser-harness browser control.

## Required reading order

1. Clone or update the repo into a durable path such as `~/src/browser-harness`.
2. Read `install.md` before installing or reconnecting.
3. Read repo `SKILL.md` for normal usage.
4. Always read `src/browser_harness/helpers.py`; the callable helper functions are there.

## Install

```bash
mkdir -p ~/src
if [ -d ~/src/browser-harness/.git ]; then
  git -C ~/src/browser-harness pull --ff-only
else
  git clone https://github.com/browser-use/browser-harness ~/src/browser-harness
fi
cd ~/src/browser-harness
uv tool install -e .
command -v browser-harness
mkdir -p "${CODEX_HOME:-$HOME/.codex}/skills/browser-harness"
ln -sf "$PWD/SKILL.md" "${CODEX_HOME:-$HOME/.codex}/skills/browser-harness/SKILL.md"
browser-harness --doctor
```

`browser-harness --doctor` exits nonzero when not attached; inspect the output rather than treating nonzero as fatal.

## Attach to the user's real Chrome

Prefer:

```bash
cd ~/src/browser-harness
browser-harness --setup
```

If the setup reports `DevToolsActivePort not found`, remote debugging is not enabled for the current Chrome profile. Open and activate the setup tab so the user can see it:

```bash
python3 - <<'PY'
import shutil, subprocess
url='chrome://inspect/#remote-debugging'
for cmd in [['xdg-open',url], ['google-chrome',url], ['google-chrome-stable',url], ['chromium',url], ['chromium-browser',url], ['microsoft-edge',url], ['brave-browser',url]]:
    if shutil.which(cmd[0]):
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print('opened_with', cmd[0])
            break
        except Exception as e:
            print('failed', cmd[0], e)
PY
```

Tell the user directly in chat to choose their normal profile if prompted, tick “Discover network targets”, and click “Allow”. Do not rely on the clarify tool in Telegram contexts; it may be unavailable.

While the user acts, poll rather than stopping completely:

```bash
cd ~/src/browser-harness
while true; do
  date '+%H:%M:%S'
  browser-harness --doctor || true
  if browser-harness --doctor 2>/dev/null | grep -q '\[ok  \] daemon alive'; then break; fi
  sleep 3
done
```

For long polling, run it as a tracked background process with notification, not shell `&` in a foreground terminal call.

## Verification

After attach succeeds, verify with a visible/active repo tab:

```bash
browser-harness -c '
new_tab("https://github.com/browser-use/browser-harness")
wait_for_load()
print(page_info())
'
```

Use `new_tab(url)` for first navigation so the user's active tab is not clobbered. When opening setup or verification tabs, ensure they are activated/visible.

## Demo policy

After install and verification:

1. Leave `https://github.com/browser-use/browser-harness` open in the user's real browser.
2. Detect whether the user is logged in to GitHub.
3. If logged in, ask whether to star the repo as a quick interaction demo; only click Star after explicit yes.
4. If not logged in, go to `https://browser-use.com`.

## Pitfalls

- Do not skip reading `install.md`, repo `SKILL.md`, and `helpers.py`; the user may explicitly require this.
- `browser-harness --doctor` may say optional `profile-use` and `BROWSER_USE_API_KEY` are missing; these are not required for local real-Chrome attach.
- Foreground terminal calls reject commands that use shell backgrounding (`&`). Use `terminal(background=true)` for long polling or long-lived processes.
- If setup fails with stale websocket/socket errors after attach, restart the daemon once using `from browser_harness.admin import restart_daemon` as documented in `install.md`.
