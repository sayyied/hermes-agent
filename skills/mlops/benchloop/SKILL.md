---
name: benchloop
description: Use when installing, running, or interpreting BenchLoop local/cloud LLM benchmarks and its dashboard. Covers Travis's local install path, provider options, no-submit safety, harness selection, verification, and result export.
version: 1.2.0
author: Sayeeda
license: MIT
metadata:
  hermes:
    tags: [llm-evaluation, benchmarking, local-llm, dashboard, openai-compatible, ollama]
    related_skills: [evaluating-llms-harness, serving-llms-vllm, hermes-agent-skill-authoring]
---

# BenchLoop

## References

- `references/xai-oauth-proxy-benchmarking.md` — session-proven recipe for benchmarking xAI SuperGrok / X Premium+ OAuth accounts through `hermes proxy` without using an API key, including model discovery, endpoint gotcha, and post-run hygiene.
- `references/codex-oauth-proxy-benchmarking.md` — session-proven recipe for benchmarking GPT subscription models through the Hermes `codex` proxy, including true client-side streaming, exact model-slug probes, usage preservation, tool-call boundaries, and fair comparison interpretation.
- `references/multi-model-swe-evaluation-contract.md` — four-move anti-drift pattern for expanding from quick benchmarks into controlled coding, SWE, terminal, and agentic evaluation with pinned sources, frozen task allowlists, parity tracks, scoring, and a contract lock.
- `references/pilot-to-scale-benchmark-operations.md` — operational pattern for separating installation from residual task materialization, exposing workload/ETA before launch, reporting long-wave progress, and amending pilot concurrency before thousand-attempt scale execution.

## Overview

BenchLoop is a local-first CLI and bundled web dashboard for benchmarking LLMs on local hardware or OpenAI-compatible remote/cloud endpoints. It scores speed, tool calling, coding, data extraction, instruction following, reasoning/math, and multi-turn agent behavior, then stores full receipts under `~/.bench-loop/runs/`.

On this machine it is installed from source in editable mode:

```bash
/home/tcf/tools/bench-loop
uv tool install --editable /home/tcf/tools/bench-loop
benchloop --version
```

Installed console commands: `benchloop` and `bench-loop`.

## When to Use

Use this skill when Travis asks to:

- install or update BenchLoop
- benchmark a local Ollama, LM Studio, llama.cpp/vLLM/sglang/Jan/MLX, or other OpenAI-compatible endpoint
- compare harness formats such as raw, Hermes tags, Qwen tags, or Pi-style thinking/tool tags
- launch or smoke-test the local BenchLoop dashboard
- export local run receipts for sharing or audit
- interpret BenchLoop run scores and proof artifacts
- expand a quick model comparison into coding, repository-SWE, terminal, or agentic evaluation; freeze a multi-model evaluation contract before installing more harnesses or running new task sets

Do not use this as the only evidence for production model quality. BenchLoop is a practical local benchmark, not a substitute for task-specific evals on Travis's actual application data.

## Installed State

Current verified install:

```bash
bench-loop, version 0.2.3
```

Source checkout:

```bash
cd /home/tcf/tools/bench-loop
git log --oneline -1
# 65a4a07 feat: add OAuth, rankings, share cards, user profiles, cloud/local split
```

Verification already performed once at install time:

```bash
cd /home/tcf/tools/bench-loop
uv run pytest -q
# 10 passed in 0.02s
```

Dashboard smoke test at install time:

```bash
benchloop dashboard --host 127.0.0.1 --port 8877
# GET /              -> 200
# GET /api/health    -> 200 {"status":"ok","version":"0.2.3",...}
# GET /api/hardware  -> 200
```

## Safety: Publishing and API Keys

BenchLoop README says completed local benchmark runs auto-publish to `https://api.bench-loop.com/submit` / `https://bench-loop.com/leaderboard` unless disabled.

Default defensive posture for Travis:

```bash
export BENCHLOOP_NO_SUBMIT=1
```

Use that before private/local exploratory runs unless Travis explicitly wants public leaderboard submission.

Never place real API keys in chat or shell history. Prefer environment variables already configured by Travis. If a remote provider key is needed and not present, ask Travis to set it outside the chat.

## Quick Commands

Inspect installation:

```bash
benchloop --version
benchloop info
benchloop suites
benchloop run --help
```

List suites:

```bash
benchloop suites
# agent: 8 tasks
# coding: 12 tasks
# dataextract: 15 tasks
# instructfollow: 15 tasks
# reasonmath: 15 tasks
# speed: 9 tasks
# toolcall: 15 tasks
```

Run against local Ollama default endpoint:

```bash
export BENCHLOOP_NO_SUBMIT=1
benchloop run \
  --model qwen3:8b \
  --endpoint http://localhost:11434 \
  --provider ollama
```

Run a small smoke subset first:

```bash
export BENCHLOOP_NO_SUBMIT=1
benchloop run \
  --model qwen3:8b \
  --endpoint http://localhost:11434 \
  --provider ollama \
  --suites speed,reasonmath
```

Run against OpenAI-compatible local/remote endpoint:

```bash
export BENCHLOOP_NO_SUBMIT=1
benchloop run \
  --model <model-name> \
  --provider openai_compat \
  --endpoint http://127.0.0.1:8000/v1
```

For remote/cloud OpenAI-compatible APIs:

```bash
export BENCHLOOP_NO_SUBMIT=1
benchloop run \
  --model <provider-model> \
  --provider openai_compat \
  --endpoint https://api.example.com/v1 \
  --remote
```

Provider examples:

```bash
# xAI API. Set the real key outside chat, then map it to OPENAI_API_KEY
# because BenchLoop's openai_compat provider reads OPENAI_API_KEY or --api-key.
export BENCHLOOP_NO_SUBMIT=1
export OPENAI_API_KEY="$XAI_API_KEY"
benchloop run \
  --model grok-4 \
  --provider openai_compat \
  --endpoint https://api.x.ai/v1 \
  --remote \
  --suites speed,reasonmath,instructfollow,dataextract

# OpenAI platform API key, not Codex CLI/OAuth account auth.
export BENCHLOOP_NO_SUBMIT=1
export OPENAI_API_KEY="<set outside chat>"
benchloop run \
  --model gpt-4.1 \
  --provider openai_compat \
  --endpoint https://api.openai.com/v1 \
  --remote
```

OAuth/subscription-account benchmarking via Hermes proxy:

```bash
# Check which OAuth-backed proxy adapters are available/ready.
hermes proxy providers
hermes proxy status

# xAI SuperGrok / X Premium+ OAuth account path.
# This machine currently reports xAI Grok OAuth as ready.
export BENCHLOOP_NO_SUBMIT=1
hermes proxy start --provider xai --host 127.0.0.1 --port 8645

# In another shell, point BenchLoop at the local proxy.
# The dummy key is fine; the proxy replaces it with Hermes-managed OAuth credentials.
export OPENAI_API_KEY=dummy
benchloop run \
  --model grok-build-0.1 \
  --provider openai_compat \
  --endpoint http://127.0.0.1:8645 \
  --remote \
  --suites speed,reasonmath,instructfollow,dataextract
```

Important endpoint nuance: BenchLoop appends `/v1/chat/completions` to the endpoint. Hermes proxy serves forwarded OpenAI-compatible routes under `/v1`, so pass the base endpoint without `/v1`: `http://127.0.0.1:8645`.

Codex subscription/OAuth account benchmarking is supported when Hermes has the `codex` proxy adapter available:

```bash
export BENCHLOOP_NO_SUBMIT=1
hermes proxy start --provider codex --host 127.0.0.1 --port 8655
```

Then point BenchLoop at the local proxy:

```bash
export BENCHLOOP_NO_SUBMIT=1
export OPENAI_API_KEY=dummy
benchloop run \
  --model gpt-5.5 \
  --provider openai_compat \
  --endpoint http://127.0.0.1:8655 \
  --remote \
  --harness raw \
  --suites speed,reasonmath,instructfollow,dataextract
```

The proxy uses Hermes-managed `openai-codex` OAuth credentials, forwards upstream to `https://chatgpt.com/backend-api/codex`, and translates OpenAI-style Chat Completions into the Codex Responses API. The current local implementation supports text, streaming, function-tool schemas, `tool_choice`, `parallel_tool_calls`, assistant tool-call history, tool-result history, mixed assistant text plus tool calls, explicit function `strict`, dense streaming tool indexes, and duplicate-safe completion events. Use any dummy client bearer; the proxy attaches the real OAuth bearer server-side. Before relying on tool parity after a Hermes update, rerun the focused proxy tests and one live Harbor parity smoke. Do not leave proxy processes running after benchmark smoke tests unless explicitly requested.

Codex proxy streaming: the Hermes `codex` proxy translates upstream Codex Responses SSE into OpenAI-compatible `chat.completion.chunk` SSE for both text and function-call deltas. BenchLoop can measure TTFT, generation tok/s, and remote speed scores through `openai_compat`; agentic consumers should additionally verify tool-call history and finish reasons with a real tool round-trip.

Codex model-slug discovery: when a newly granted GPT model is rejected by the ChatGPT Codex backend, smoke-test the exact subscription slug before a full run. On 2026-07-09, `gpt-5.6` returned “not supported when using Codex with a ChatGPT account,” while `gpt-5.6-sol` streamed successfully and was the correct benchmark slug. Do not assume the public family name is the Codex subscription model ID.

Stamp hardware manually when benchmarking through a tunnel or proxy:

```bash
benchloop run \
  --model <model> \
  --endpoint <endpoint> \
  --provider openai_compat \
  --hardware "NVIDIA RTX 4090 24GB" \
  --gpu "NVIDIA RTX 4090" \
  --gpu-memory-gb 24
```

## Harness Selection

BenchLoop supports these harnesses:

| Harness | Use for |
|---|---|
| `raw` | Native model/provider behavior and native tool calling |
| `hermes` | Models expected to emit `<tool_call>{...}</tool_call>` style Hermes tags |
| `qwen` | Qwen-style `<function_call>{...}</function_call>` tool format |
| `pi` | Pi-style `<think>...</think>` plus Hermes-compatible tool tags |

Examples:

```bash
benchloop run --model qwen3:8b --harness raw
benchloop run --model qwen3:8b --harness hermes
benchloop run --model qwen3:8b --harness qwen
benchloop run --model qwen3:8b --harness pi
```

For Hermes model/tool-format investigations, run at least `raw` and `hermes` on the same endpoint/model before drawing conclusions.

## Dashboard

Launch local dashboard:

```bash
benchloop dashboard --host 127.0.0.1 --port 8877
# open http://127.0.0.1:8877
```

Smoke-test without leaving it running:

```bash
benchloop dashboard --host 127.0.0.1 --port 8877 &
PID=$!
python3 - <<'PY'
import urllib.request
for path in ['/', '/api/health', '/api/hardware']:
    r = urllib.request.urlopen('http://127.0.0.1:8877' + path, timeout=5)
    print(path, r.status, r.read(120).decode('utf-8', errors='replace').replace('\n', ' '))
PY
kill "$PID"
```

For a service template only, do not modify systemd automatically without Travis's explicit approval:

```bash
benchloop dashboard --service-template systemd
```

## Exporting Results

Runs persist under:

```bash
~/.bench-loop/runs/
```

Export local runs:

```bash
benchloop export --output /tmp/benchloop-runs.json
```

Before reporting results, include:

- model name
- provider and endpoint class, but never secrets
- harness
- suites run
- hardware stamp
- overall/quality/speed/reliability scores
- run path or export path
- whether `BENCHLOOP_NO_SUBMIT=1` was set

## Update Workflow

```bash
cd /home/tcf/tools/bench-loop
git pull --ff-only
uv tool install --editable /home/tcf/tools/bench-loop
benchloop --version
uv run pytest -q
benchloop info
```

If upstream changes CLI behavior, update this skill immediately.

## Common Pitfalls

1. Auto-publishing is easy to miss. Set `BENCHLOOP_NO_SUBMIT=1` for private exploratory runs unless public submission is intended.
2. The PyPI package is `benchloop-cli`, but the commands are `benchloop` and `bench-loop`.
3. Do not benchmark against a nonexistent endpoint. First check the server is up with a lightweight request or provider-specific command.
4. Do not call a benchmark PASS if only the CLI imports. Verify `benchloop info`, run tests when changing the checkout, and smoke the dashboard if dashboard use is part of the task.
5. Remote/cloud results use different speed scoring; do not compare local and remote speed scores as if they were identical hardware measurements.
6. If a benchmark uses a tunnel/proxy, stamp hardware manually or the leaderboard/proof will be misleading.
7. Do not store API keys in commands that may land in shell history; use environment variables or ask Travis to configure credentials externally.
8. When BenchLoop expands into SWE or agentic evaluation, stop ad hoc runs and freeze the contract first: exact model IDs, suite-specific equal adapters, source/dataset/harness/image revisions, materialized task allowlists, executable budgets, scoring, and failure taxonomy. Do not infer task counts from historical docs; enumerate and hash the exact dataset asset. See `references/multi-model-swe-evaluation-contract.md`.
9. Treat a proxy process SIGTERM after a completed run as expected cleanup only after verifying the benchmark process exited successfully and the result file exists.
10. Do not use a historical non-streaming Codex run for speed comparison after streaming passthrough exists.
11. Keep `contract valid`, `configuration locked`, `execution ready`, and `execution authorized` as separate gates. A valid configuration with explicit blockers must not be presented as run-ready.
12. Audit native benchmark adapters before use: default dataset loaders, dependency ranges, reconstructed verifiers, and mutable image tags can defeat otherwise correct source pins.
13. Before launching an hours-long matrix, expose the workload arithmetic, concurrency policy, and suite-aware ETA range. Do not surprise Travis after launch. Treat pilot-to-scale as a separate operational gate: derive the residual task set, distinguish already-installed harnesses from tasks still needing materialization, and amend conservative pilot concurrency before thousand-attempt scale execution. See `references/pilot-to-scale-benchmark-operations.md`.

## Verification Checklist

- [ ] `benchloop --version` returns the expected version.
- [ ] `benchloop info` lists suites and harnesses.
- [ ] If install/update touched the source checkout, `uv run pytest -q` passes from `/home/tcf/tools/bench-loop`.
- [ ] Before a private run, `BENCHLOOP_NO_SUBMIT=1` is set or public submission is explicitly intended.
- [ ] Endpoint is reachable before a long benchmark.
- [ ] Correct provider is selected: `ollama` for Ollama; `openai_compat` for OpenAI-compatible servers.
- [ ] Correct harness is selected for the model/tool-call format being tested.
- [ ] Dashboard tasks include `/`, `/api/health`, and `/api/hardware` smoke checks.
- [ ] Final report includes exact commands, real output, run/export path, and caveats.
