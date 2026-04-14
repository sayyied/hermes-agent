---
name: prometheus-abliteration
description: "Automated LLM abliteration using Prometheus — finds optimal parameters for removing refusal behaviors while preserving model intelligence. Uses Optuna TPE optimization, achieves 0-1.5% refusal rate with 0.01 KL divergence."
version: 1.0.0
author: Wangzhang Wu
license: AGPL-3.0
source: https://github.com/wangzhangwu/prometheus
requirements:
  - python>=3.10
  - prometheus-llm (pip install)
  - CUDA-capable GPU (recommended)
env_vars:
  - HF_TOKEN (for model download/upload)
  - OPENROUTER_API_KEY (for evaluation)
linked_files:
  scripts/prometheus: Wrapper script to run Prometheus
---

# Prometheus Abliteration

Automated abliteration for any transformer model. Removes refusal behaviors surgically while preserving intelligence.

## Quick Start

```bash
# Install
pip install -U prometheus-llm

# Run abliteration
prometheus --model Qwen/Qwen3-4B-Instruct-2507

# Or use local project
cd ~/hermes/projects/prometheus
python scripts/run_prometheus.py --model <model>
```

## How It Works

1. **Compute refusal directions** — extract per-layer residual activations
2. **Orthogonalize** — isolate refusal signal from normal responses  
3. **Abliterate via LoRA** — apply rank-1 weight modifications
4. **Optimize** — Optuna TPE searches for Pareto-optimal configuration

## Project Location

Full implementation at: `~/hermes/projects/prometheus/`

## Results

| Model | Refusals | KL Divergence |
|-------|----------|---------------|
| Qwen3.5-35B-A3B | 1.5% | 0.0035 |
| Qwen3.5-27B | 1.5% | 0.0051 |
| GLM-4.7-Flash | 1% | 0.0133 |

See https://huggingface.co/wangzhang for abliterated models.
