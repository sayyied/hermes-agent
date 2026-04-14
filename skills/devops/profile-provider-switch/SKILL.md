---
name: profile-provider-switch
description: Switch provider for isolated agent profiles (The Seven) — config, auth, service restart
category: devops
---

# Switch Provider for Isolated Profiles

Switch all Seven (or subset) of isolated agent profiles from one provider to another (e.g., OpenRouter → Nous).

## Prerequisites

- Root auth store (`~/.hermes/auth.json`) must already have credentials for the target provider
- Target provider must be configured and working on at least one profile first

## Steps

### 1. Update config.yaml for each profile

Each profile has `~/.hermes/profiles/{name}/config.yaml` with a `model:` section:

```yaml
model:
  provider: nous                    # ← change this
  base_url: https://inference-api.nousresearch.com/v1  # ← change this
  default: xiaomi/mimo-v2-pro
  api_key: '***'
  api_mode: anthropic-messages
```

**Important:** The `api_key` in config.yaml may be ignored for OAuth-based providers (Nous). Credentials resolve from `auth.json` via the runtime provider system.

**Also check `fallback_providers:`** — sed can accidentally clobber this section too. The fallback should keep the OLD provider as backup.

### 2. Copy auth credentials to each profile

Each profile has its own `~/.hermes/profiles/{name}/auth.json`. Copy provider credentials from root:

```python
import json
from pathlib import Path

root_auth = json.loads((Path.home() / '.hermes' / 'auth.json').read_text())
provider_state = root_auth['providers']['nous']  # or target provider
credential_pool = root_auth.get('credential_pool', {}).get('nous', [])

for name in ['ada', 'adila', 'amara', 'lakshmi', 'makeda', 'shifa']:
    auth_path = Path.home() / '.hermes' / 'profiles' / name / 'auth.json'
    profile_auth = json.loads(auth_path.read_text()) if auth_path.exists() else {
        "version": 1, "providers": {}, "credential_pool": {}
    }
    profile_auth.setdefault('providers', {})['nous'] = provider_state.copy()
    if credential_pool:
        profile_auth.setdefault('credential_pool', {})['nous'] = [e.copy() for e in credential_pool]
    auth_path.write_text(json.dumps(profile_auth, indent=2))
```

### 3. Kill old gateway processes

Old processes hold PID locks. Kill them before restarting:

```bash
# Find old PIDs
ps aux | grep "gateway run --replace" | grep -v grep

# Kill them (NOT sayeeda PID 1085)
kill <pids>
```

### 4. Restart services

```bash
# Kill old processes first, then restart
sudo systemctl restart hermes-agent@{ada,adila,amara,lakshmi,makeda,shifa}.service
```

**Known issue:** `--replace` flag in ExecStart can cause systemd conflicts. If services fail with "Gateway already running", manually kill old PIDs first, then `systemctl restart`.

### 5. Verify

```bash
# Check processes are alive
ps aux | grep "gateway run --replace" | grep -v grep

# Check their HERMES_HOME env
for pid in <pids>; do
  cat /proc/$pid/environ | tr '\0' '\n' | grep HERMES_HOME
done
```

## Pitfalls

- **`/model` without `--provider` resolves to OpenRouter first** — the alias fallback checks `("openrouter", "nous")` in order. Always use `/model mimo --provider nous`.
- **`sed` is too aggressive** — it can clobber `fallback_providers:` section too. Use Python/YAML lib or carefully scoped sed with context ranges.
- **Stale PID locks** — old gateway processes must be killed before `systemctl restart`, or the service fails with "Gateway already running (PID XXXX)".
- **Auth tokens expire** — Nous OAuth tokens have short TTL. The runtime provider auto-mints/renew, but copied credentials may expire quickly. The auth system handles renewal on first use.
- **Each profile is fully independent** — config, auth, memory, sessions are all separate. Changes to one profile don't affect others.
- **Don't sed blindly across YAML** — the same key names appear in multiple sections (primary model vs fallback_providers). Use targeted sed with context ranges or Python YAML parsing.
