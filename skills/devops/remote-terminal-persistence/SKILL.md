---
name: remote-terminal-persistence
description: Use when setting up, auditing, or explaining persistent remote terminal access from mobile or unreliable clients. Covers SSH clients such as Termius, tmux/server-side persistence, Tailscale targets, keepalives, helper commands, and verification without confusing client reconnect behavior with process persistence.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [ssh, tmux, termius, android, tailscale, persistence, terminal]
    related_skills: [hermes-relay-tailscale, linux-system-backup-restore]
---

# Remote Terminal Persistence

## Overview

Use this skill when Travis needs reliable shell continuity across Android app minimization, mobile network drops, laptop sleep/reconnects, or unstable SSH clients. The core rule is layered responsibility:

- The mobile terminal app or SSH client is the door.
- SSH is the transport.
- tmux/screen/systemd is the persistence layer on the machine doing the work.

For normal laptop/server work, persistent sessions should live on the laptop/server, not on the Android phone. A tmux installed inside Termux only protects work running on the phone; it does not protect laptop processes if the SSH session is plain and the remote side has no multiplexer.

## When to Use

Use when the user asks about:

- Termius, JuiceSSH, ConnectBot, Termux SSH, or Android SSH workflows.
- Keeping commands alive after minimizing or closing a mobile app.
- Configuring tmux for remote persistence.
- Choosing between local-phone tmux and server/laptop tmux.
- Tailscale-based SSH access from Android to a Linux host.
- SSH keepalives for mobile clients.

Do not use for:

- Hermes Android Relay app setup; use the Hermes Relay skills.
- Long-running production services that should be managed by systemd, Docker, supervisord, or Kubernetes.
- One-off command execution where persistence is irrelevant.

## Mental Model to Explain

Use the door/room framing because it prevents confusion:

```text
Android SSH client -> SSH connection -> remote machine -> tmux session -> shell/processes
Termius           = door/window
SSH               = hallway/transport
tmux on remote    = persistent room/workspace
processes         = work inside the room
```

If Android kills the client, the door closes. If the work is inside remote tmux, the room and work remain. If the work is only inside a plain SSH shell, many foreground processes die when the SSH session dies.

## Setup Workflow

### 1. Inspect the remote host

Check the actual machine that should keep the work alive:

```bash
hostnamectl 2>/dev/null || uname -a
id
command -v tmux && tmux -V
command -v sshd || command -v ssh
systemctl is-active ssh 2>/dev/null || systemctl is-active sshd 2>/dev/null || true
ip -brief addr show scope global 2>/dev/null || true
command -v tailscale && tailscale status --self && tailscale ip -4
```

Look for:

- tmux installed on the remote host.
- SSH server active/enabled if the mobile client connects inbound.
- Tailscale IP for stable private access.
- LAN IP as fallback only when the phone is on the same Wi-Fi.

### 2. Configure tmux defaults

Create `~/.tmux.conf` on the remote host with practical mobile-friendly defaults:

```tmux
set -g default-terminal "tmux-256color"
set -g history-limit 100000
set -sg escape-time 10
set -g base-index 1
setw -g pane-base-index 1
set -g renumber-windows on
set -g mouse on

bind r source-file ~/.tmux.conf \; display-message "tmux config reloaded"
bind | split-window -h -c "#{pane_current_path}"
bind - split-window -v -c "#{pane_current_path}"
bind c new-window -c "#{pane_current_path}"
setw -g mode-keys vi
```

Avoid making tmux auto-attach from `.bashrc` by default. Auto-attach can break non-interactive commands, scp/sftp sessions, automation, and nested terminal flows. Prefer an explicit helper command.

### 3. Add an explicit attach/create helper

Create a user-level helper such as `~/.local/bin/main`:

```bash
#!/usr/bin/env bash
set -euo pipefail
if tmux has-session -t main 2>/dev/null; then
  exec tmux attach-session -t main
fi
exec tmux new-session -s main
```

Then make it executable:

```bash
chmod +x ~/.local/bin/main
```

This gives the user one command after SSH login:

```bash
main
```

Alternative one-liner:

```bash
tmux new-session -A -s main
```

### 4. Add shell aliases, not mandatory auto-start

In `~/.bash_aliases` or equivalent:

```bash
alias tma='tmux new-session -A -s main'
alias tls='tmux ls'
alias ta='tmux attach-session -t'
alias tn='tmux new-session -s'
alias td='tmux detach-client'
alias tk='tmux kill-session -t'
```

A useful target helper:

```bash
ssh-target() {
  printf 'Tailscale SSH target: %s@%s\n' "$USER" "$(tailscale ip -4 2>/dev/null | head -n1)"
  printf 'LAN SSH target:       %s@%s\n' "$USER" "$(ip -4 -brief addr show scope global | awk '$1 !~ /^(docker|br-|tailscale)/ {split($3,a,"/"); print a[1]; exit}')"
}
```

### 5. Configure SSH keepalives as hygiene, not persistence

SSH keepalives can clean up dead mobile connections and reduce stale client hangs. They do not keep foreground shell processes alive; tmux does that.

Drop-in example:

```text
# /etc/ssh/sshd_config.d/99-mobile-keepalive.conf
TCPKeepAlive yes
ClientAliveInterval 60
ClientAliveCountMax 3
```

Verify syntax before reload:

```bash
sudo sshd -t
sudo systemctl reload ssh || sudo systemctl reload sshd
sudo sshd -T | grep -E '^(tcpkeepalive|clientaliveinterval|clientalivecountmax) '
```

## Android / Termius Handoff

Recommended user-facing instructions:

1. In Termius, create a host using the remote machine's Tailscale IP when available.
2. SSH into the remote machine.
3. Run `main` or `tmux new-session -A -s main` immediately.
4. Work inside tmux.
5. Detach with `Ctrl+b` then `d` before intentionally leaving.
6. If Android kills Termius or the network drops, reconnect and run `main` again.

Tell the user to exempt both the SSH client and Tailscale from Android battery optimization when possible. Still treat tmux as the actual persistence guarantee because Android can kill background apps anyway.

## Verification Checklist

- [ ] `tmux -V` succeeds on the remote host.
- [ ] `tmux source-file ~/.tmux.conf` succeeds inside a tmux server/session.
- [ ] `main` helper exists, is executable, and attaches/creates session `main`.
- [ ] `tmux ls` shows the persistent session.
- [ ] SSH server is active/enabled when inbound SSH is required.
- [ ] Tailscale IP and LAN fallback are identified and reported separately.
- [ ] SSH keepalive drop-in passes `sshd -t` before reload.
- [ ] Final user instructions distinguish Termius/client persistence from remote tmux process persistence.

## Common Pitfalls

1. **Installing tmux on the wrong side.** tmux on Android only protects Termux/on-phone work. Laptop/server work needs tmux on the laptop/server.

2. **Trusting Android background behavior.** Termius may stay alive for a while, but Android battery management and network changes can still disconnect it. Do not sell the client app as the persistence layer.

3. **Confusing keepalives with persistence.** SSH keepalives help detect dead connections; they do not protect foreground remote processes after disconnect.

4. **Auto-attaching tmux in `.bashrc` too aggressively.** It can interfere with scripts, scp/sftp, non-interactive SSH commands, and nested sessions. Use an explicit `main` helper unless the user specifically wants forced auto-attach.

5. **Reporting only configuration, not verification.** Always verify that tmux can create/list a session and that SSH config syntax is valid after system-level changes.

6. **Forgetting the network layer.** On Android, Tailscale is usually the best stable target across networks. LAN IPs are useful fallbacks but change more often and only work on local Wi-Fi.

## References

- `references/android-termius-tmux-tcf-ai-2026-05-26.md` — concrete verified setup pattern from Travis's Android Termius to Linux laptop configuration.
