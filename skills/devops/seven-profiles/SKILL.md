---
name: seven-profiles
description: Manage The Seven's profile-based agent instances — config, auth, provider switching
category: devops
---

# The Seven — Profile Management

The Seven (Sayeeda, Ada, Makeda, Amara, Lakshmi, Shifa, Adila) each run as **isolated profile-based agents** managed by systemd.

## Architecture

- **Profile dirs**: `~/.hermes/profiles/<name>/` (each has own `config.yaml`, `auth.json`)
- **Services**: `hermes-agent@<name>.service` (systemd template units)
- **NOT delegation** — each is a separate agent instance with its own context
- **NOT cron** — they run as persistent gateway services
- Main Sayeeda runs on `~/.hermes/config.yaml` (root config), not in profiles

## Switching Provider for All Profiles

When changing the model provider (e.g. OpenRouter → Nous), **three things** must be updated per profile:

### 1. config.yaml — model section

```yaml
model:
  provider: nous
  base_url: https://inference-api.nousresearch.com/v1
  default: xiaomi/mimo-v2-pro
  api_mode: anthropic-messages
```

⚠️ **PITFALL**: Do NOT use `sed` to blindly replace provider/base_url everywhere. The `fallback_providers` section must stay on the OLD provider (OpenRouter). Use targeted sed with line-range scoping:

```bash
# GOOD: Only update the primary model section, not fallback
sed -i '0,/provider: openrouter/s/provider: openrouter/provider: nous/' config.yaml

# BAD: Replaces ALL occurrences including fallback_providers
sed -i 's|provider: openrouter|provider: nous|g' config.yaml
```

Fix fallback if clobbered:
```bash
sed -i '/fallback_providers:/,/api_key:/{s|provider: nous|provider: openrouter|;s|base_url: .*nousresearch.*|base_url: https://openrouter.ai/api/v1|}' config.yaml
```

### 2. auth.json — credentials

Each profile has its own `auth.json`. Providers like Nous use OAuth device code flow — credentials must be copied from root:

```python
import json
from pathlib import Path

root_auth = json.loads((Path.home() / '.hermes' / 'auth.json').read_text())
nous_state = root_auth.get('providers', {}).get('nous', {})
nous_pool = root_auth.get('credential_pool', {}).get('nous', [])

for name in ['ada', 'adila', 'amara', 'lakshmi', 'makeda', 'shifa']:
    p = Path.home() / '.hermes' / 'profiles' / name / 'auth.json'
    data = json.loads(p.read_text()) if p.exists() else {"version": 1, "providers": {}, "credential_pool": {}}
    data.setdefault('providers', {})['nous'] = nous_state.copy()
    if nous_pool:
        data.setdefault('credential_pool', {})['nous'] = [e.copy() for e in nous_pool]
    p.write_text(json.dumps(data, indent=2))
```

### 3. Restart services

Two methods — use whichever matches how profiles were started:

**Method A: Gateway --replace (recommended for manual auth updates)**
```bash
for name in ada adila amara lakshmi makeda shifa; do
  HERMES_HOME=~/.hermes/profiles/$name python -m hermes_cli.main gateway run --replace
done
```
The `--replace` flag kills the old process and starts fresh. No PID cleanup needed.

**Method B: systemd (if profiles run as services)**
```bash
# Kill stale PIDs first if --replace conflicts with systemd
ps aux | grep "gateway run --replace" | grep -v grep
kill <stale_pids>

systemctl restart hermes-agent@{ada,adila,amara,lakshmi,makeda,shifa}.service
```

⚠️ **Always ask user before restarting** — may disrupt active work.

## Verification

```bash
# Check service status
systemctl list-units --type=service | grep hermes-agent

# Check config
grep -A 6 "^model:" ~/.hermes/profiles/<name>/config.yaml

# Check auth
python3 -c "import json; d=json.loads(open('/home/tcf/.hermes/profiles/<name>/auth.json').read()); print(list(d.get('providers',{}).keys()))"
```

## Troubleshooting

### Tool import errors after codebase updates

If profiles show errors like:
- `ToolRegistry.register() got an unexpected keyword argument 'max_result_size_chars'`
- `cannot import name 'tool_error' from 'tools.registry'`
- `cannot import name '_resolve_zai_base_url' from 'hermes_cli.auth'`

**Cause**: Stale `__pycache__` bytecode from before the codebase was updated. Python loads cached `.pyc` files that lack new parameters/functions.

**Fix**:
```bash
# Clear all bytecode cache
find ~/.hermes/hermes-agent -name "__pycache__" -type d -exec rm -rf {} +

# Restart all profile gateways
for name in ada adila amara lakshmi makeda shifa; do
  HERMES_HOME=~/.hermes/profiles/$name python -m hermes_cli.main gateway run --replace
done
```

This is a recurring issue after tool registration signature changes. Always clear __pycache__ before restarting profiles after a codebase update.

## Key Gotchas

1. **Auth is per-profile** — root `~/.hermes/auth.json` ≠ profile auth. Credentials must be explicitly copied.
2. **sed is too broad** — config.yaml has multiple `provider:` sections (primary + fallback). Scope edits carefully.
3. **OAuth tokens expire** — Nous access tokens (~15 min) and agent keys (~24 hr) auto-refresh, but profiles need their auth.json updated when tokens rotate. If a profile's creds go stale, re-copy from root.
4. **api_key in config.yaml** — For Nous, the actual key is resolved from auth.json (credential pool), not config.yaml. The config.api_key field may be stale and won't cause issues as long as auth.json is correct.
5. **Stale __pycache__** — After codebase updates, always clear bytecode cache or profiles will fail with import errors.
