---
name: hermes-model-catalog-debugging
description: Debug Hermes model catalog, provider picker, and gateway model-menu mismatches — especially when new provider models exist in cache/API but are missing from Telegram or CLI menus.
category: devops
version: 0.1
---

# Hermes Model Catalog Debugging

Use this skill when a Hermes provider/model appears supported but is missing, mislabeled, stale, or unselectable in `hermes model`, `/model`, Telegram/Discord model pickers, provider routing, or gateway sessions.

## Core principle

Separate four truths before fixing anything:

1. **Durable catalog truth** — provider API, models.dev cache, docs manifest, or static fallback.
2. **Fresh-process picker truth** — what a new Python process returns from Hermes catalog helpers.
3. **Live gateway UI truth** — what Telegram/Discord/current gateway process shows after already importing code and caches.
4. **Runtime switch truth** — whether an explicit `/model <id> --provider <provider>` succeeds even if the button menu is stale.

Do not assume the UI menu is authoritative. Do not hardcode one new model as the fix when the bug is stale catalog plumbing.

## Required workflow

### 1. Verify active Hermes home/repo

Before inspecting files, verify the live home and source path. Do not assume `/root`, `/home/oai`, or a profile path.

Useful probes:

```bash
printf 'USER=%s HOME=%s PWD=%s\n' "$USER" "$HOME" "$PWD"
command -v hermes
hermes --version
hermes config path
hermes config env-path
```

### 2. Identify the provider slug and model id shape

Provider and aggregator slugs can differ:

- Direct provider may use `grok-4.5`.
- Aggregators may use namespaced ids such as `x-ai/grok-4.5`.
- A friendly label such as “Grok beta” is not proof of a specific model id.

Always inspect ids, not display names alone.

### 3. Inspect the durable catalog source

For models.dev-backed providers, inspect or parse `$HERMES_HOME/models_dev_cache.json`. For live API providers, check the provider `/models` route or the Hermes helper that fetches it. For static fallback providers, read `hermes_cli/models.py`.

### 4. Probe the fresh picker path

Use a fresh Python process against the same helper that the menu uses. For gateway `/model` pickers, `hermes_cli.model_switch.list_picker_providers(...)` is usually the right top-level probe. Check provider `models`, `total_models`, and whether pagination hides the target model.

### 5. Check UI pagination before declaring absence

Telegram model pickers are paginated. A missing model may simply be on page 2+ of the provider or model list. Simulate or inspect the adapter keyboard when needed.

### 6. Check live gateway reload boundary

If a fresh process sees the model but Telegram/Discord does not, compare the running gateway process start time with the catalog/code update. Long-running gateways can hold stale import-time state until restart/reload.

Never restart gateways without explicit Travis approval. Typed `/model ... --provider ... --session` can often bypass a stale button menu for testing.

## Code-fix guidance

Prefer dynamic catalog lookup over static patches:

- If a provider’s catalog is derived from disk cache or API data, do not return an import-time `_PROVIDER_MODELS[...]` snapshot in `provider_model_ids()`.
- Make both direct and OAuth variants follow the same dynamic source when they should expose the same model family.
- Add a regression test that monkeypatches the static snapshot stale and the dynamic helper fresh, then asserts the picker-facing function returns the dynamic list.
- Verify with targeted tests and a fresh picker probe.

## Common pitfalls

| Pitfall | Symptom | Fix |
|---|---|---|
| Trusting Telegram menu as source of truth | New model missing in buttons | Probe durable catalog and fresh picker helper |
| Ignoring pagination | Model appears absent but is on next page | Inspect page size/navigation or simulate keyboard |
| Hardcoding latest model id | One release fixed; next release repeats issue | Route through dynamic provider catalog helper |
| Missing provider slug differences | Direct `/model` fails with aggregator id or vice versa | Use provider-specific id shape |
| Forgetting reload boundary | Fresh tests pass, live menu stale | Explain typed bypass and request explicit restart approval |

## Reference cases

- `references/xai-grok-telegram-picker-stale-catalog.md` — xAI/Grok 4.5 missing from Telegram menu because the live gateway could hold an import-time provider model snapshot while fresh processes saw the updated models.dev cache.

## Verification checklist

- [ ] Active Hermes home and source path verified.
- [ ] Durable model source inspected.
- [ ] Fresh picker helper proves whether target model exists.
- [ ] UI pagination ruled out.
- [ ] Runtime typed switch path identified.
- [ ] If code changed, regression test covers stale snapshot vs dynamic catalog.
- [ ] Gateway restart/reload boundary clearly stated; no restart without approval.
