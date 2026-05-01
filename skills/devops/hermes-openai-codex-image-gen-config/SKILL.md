---
name: hermes-openai-codex-image-gen-config
description: Configure and verify Hermes image generation via the openai-codex plugin from NousResearch/hermes-agent PR #14317, using Codex/ChatGPT OAuth and gpt-image-2.
triggers: [openai-codex image gen, PR 14317, gpt-image-2 via codex, configure image generation, codex oauth image plugin]
---

# Hermes OpenAI-Codex Image Generation Config

Use this when Travis asks to configure Hermes for NousResearch/hermes-agent PR #14317 or to route `image_generate` through Codex/ChatGPT OAuth instead of FAL/OpenAI API keys.

## What PR #14317 Adds

- Bundled image generation backend at `plugins/image_gen/openai-codex/`
- Provider name: `openai-codex`
- Uses `gpt-image-2` through the Codex Responses `image_generation` tool
- Auth: existing Codex/ChatGPT OAuth credentials, read via `agent.auxiliary_client._read_codex_access_token`
- No `OPENAI_API_KEY` required
- Model tiers:
  - `gpt-image-2-low`
  - `gpt-image-2-medium` default
  - `gpt-image-2-high`

## Fast Path

1. Confirm repo and PR/plugin state:

```bash
cd ~/.hermes/hermes-agent
git fetch upstream pull/14317/head:pr-14317
git show --name-status --oneline pr-14317 -1
python - <<'PY'
from pathlib import Path
for p in Path('plugins/image_gen').glob('**/*'):
    if p.is_file(): print(p)
PY
```

PR #14317 should only add these files:

```text
plugins/image_gen/openai-codex/__init__.py
plugins/image_gen/openai-codex/plugin.yaml
tests/plugins/image_gen/test_openai_codex_provider.py
```

If those files already exist locally, do not merge the whole PR branch blindly. A full `HEAD..pr-14317` diff may look huge if the PR branch base is behind the local hosted Hermes version. Inspect the single commit instead.

2. Configure `~/.hermes/config.yaml`:

```yaml
image_gen:
  use_gateway: true
  provider: openai-codex
  model: gpt-image-2-medium
```

Use `gpt-image-2-low` for cheaper/faster runs or `gpt-image-2-high` for fidelity.

3. Verify Codex OAuth and provider availability:

```bash
cd ~/.hermes/hermes-agent
venv/bin/python - <<'PY'
from hermes_cli.config import load_config
cfg = load_config()
img = cfg.get('image_gen')
print('image_gen config:', img)
assert isinstance(img, dict)
assert img.get('provider') == 'openai-codex'
assert img.get('model') in {'gpt-image-2-low','gpt-image-2-medium','gpt-image-2-high'}

from agent.auxiliary_client import _read_codex_access_token
print('codex token available:', bool(_read_codex_access_token()))
assert _read_codex_access_token(), 'Run hermes auth codex first'

import importlib
mod = importlib.import_module('plugins.image_gen.openai-codex')
p = mod.OpenAICodexImageGenProvider()
print('provider name:', p.name)
print('provider available:', p.is_available())
print('default model:', p.default_model())
print('models:', [m['id'] for m in p.list_models()])
assert p.name == 'openai-codex'
assert p.is_available()
PY
```

4. Verify plugin registry discovers it:

```bash
cd ~/.hermes/hermes-agent
venv/bin/python - <<'PY'
from hermes_cli.plugins import _ensure_plugins_discovered
from agent.image_gen_registry import list_providers, get_provider
_ensure_plugins_discovered(force=True)
providers = [(p.name, p.display_name, p.is_available(), p.default_model()) for p in list_providers()]
print('registered providers:', providers)
p = get_provider('openai-codex')
assert p is not None, 'openai-codex provider not registered'
assert p.is_available(), 'openai-codex provider registered but unavailable'
PY
```

5. Run targeted tests:

```bash
cd ~/.hermes/hermes-agent
venv/bin/python -m pytest \
  tests/plugins/image_gen/test_openai_codex_provider.py \
  tests/tools/test_image_generation_plugin_dispatch.py \
  tests/hermes_cli/test_image_gen_picker.py \
  -q
```

6. Run a real dispatch smoke test:

```bash
cd ~/.hermes/hermes-agent
venv/bin/python - <<'PY'
import json
from tools.image_generation_tool import _handle_image_generate
result_json = _handle_image_generate({
    'prompt': 'tiny verification image: a single blue dot on a white background',
    'aspect_ratio': 'square',
})
print(result_json)
data = json.loads(result_json)
assert data.get('success') is True, data
assert data.get('provider') == 'openai-codex', data
assert data.get('model') in {'gpt-image-2-low','gpt-image-2-medium','gpt-image-2-high'}, data
assert data.get('image'), data
PY
```

## Pitfalls

- Do not answer from stale session context when Travis says "Done?" Search recent session only to identify the relevant task, then verify live state.
- Do not discuss compression unless the current task is actually compression-related.
- `web_extract` for GitHub PRs can fail; use `git fetch upstream pull/<PR>/head:<branch>` and `git show` instead.
- Do not merge the entire PR branch if the diff includes many unrelated deletes/rewrites; inspect the single PR commit and local files first.
- Bundled image-gen backend key is path-derived as `image_gen/openai-codex`, but runtime provider name in config is `openai-codex`.
- `hermes plugins list | grep openai-codex` may not show useful output in some environments; direct registry verification with `_ensure_plugins_discovered(force=True)` is more reliable.
- If provider is unavailable, first check Codex auth with `_read_codex_access_token()` and run `hermes auth codex` if needed.

## Expected Success Signals

- Config contains `image_gen.provider: openai-codex`
- Codex token is available
- Registry lists `('openai-codex', 'OpenAI (Codex auth)', True, 'gpt-image-2-medium')`
- Targeted pytest suite passes
- Real `_handle_image_generate` returns JSON with `success: true`, `provider: openai-codex`, and a local image path under `~/.hermes/cache/images/openai_codex_*.png`
