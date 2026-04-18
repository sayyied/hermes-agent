---
name: karpathy-autoresearch
description: "Karpathy's autoresearch — autonomous AI research that iterates on ML training overnight. Modifies code, trains, evaluates, keeps or discards. Requires NVIDIA GPU."
version: 1.0.0
author: Andrej Karpathy
license: MIT
metadata:
  hermes:
    tags: [research, ml, training, autonomous, gpu, experimentation]
    category: research
    related_skills: [llm-wiki]
    source: github/karpathy/autoresearch
  requirements:
    gpu: true
    gpu_type: nvidia
    min_vram: "24GB"
    python: "3.10+"
---

# Karpathy's Autoresearch

Autonomous AI research that iterates on ML training overnight. You give an agent a small but real LLM training setup and let it experiment autonomously. It modifies code, trains for 5 minutes, checks if val_bpb improved, keeps or discards, and repeats.

> **⚠️ GPU REQUIRED:** This needs an NVIDIA GPU (tested on H100). Will NOT run on CPU or integrated graphics.

## Repository

**Source:** https://github.com/karpathy/autoresearch
**Local path:** `~/.hermes/custom/autoresearch/`

## How It Works

Three files matter:

- **`prepare.py`** — Fixed constants, one-time data prep (downloads training data, trains BPE tokenizer), runtime utilities. Not modified.
- **`train.py`** — The file the agent edits. Contains full GPT model, optimizer (Muon + AdamW), training loop. Everything is fair game: architecture, hyperparams, optimizer, batch size.
- **`program.md`** — Instructions for the agent. This is the "research org code" — you iterate on this to find the fastest research progress.

Training runs for a **fixed 5-minute time budget** (wall clock). Metric is **val_bpb** (validation bits per byte) — lower is better.

## Setup (when GPU available)

```bash
cd ~/.hermes/custom/autoresearch

# 1. Install uv if not present
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Install dependencies
uv sync

# 3. Download data and train tokenizer (one-time, ~2 min)
uv run prepare.py

# 4. Manual test run (~5 min)
uv run train.py
```

## Running Autonomous Research

Spin up any coding agent (Claude, Codex, etc.) in the repo directory with permissions disabled:

```
Have a look at program.md and let's kick off a new experiment! Let's do the setup first.
```

The agent will:
1. Read `program.md` for instructions
2. Modify `train.py` with its hypothesis
3. Run `train.py` (5 min training)
4. Check val_bpb result
5. Keep improvement or discard
6. Repeat

## For Remote GPU Machines

If you have a remote GPU server (Lambda, RunPod, etc.):

```bash
# SSH into GPU machine
ssh gpu-server

# Clone repo
git clone https://github.com/karpathy/autoresearch.git
cd autoresearch

# Setup
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync
uv run prepare.py

# Run with Hermes agent via SSH terminal
# (Hermes can SSH in and run experiments remotely)
```

## Integration with LLM Wiki

After a research session:
1. Review the experiment log
2. Note architectural changes that improved val_bpb
3. Ingest findings into LLM wiki as a concept page
4. Cross-reference with existing ML/AI pages

## Key Concepts

- **val_bpb:** Validation bits per byte — vocab-size-independent metric for comparing architectural changes
- **program.md:** The "meta-code" — instructions for the research agent, not the model itself
- **5-minute budget:** Fixed wall-clock time per experiment, regardless of hardware
- **Autonomous loop:** Agent runs unattended overnight, accumulating experiments

## Pitfalls

- **GPU required** — will fail on CPU/integrated graphics
- **Don't modify prepare.py** — it's fixed infrastructure
- **val_bpb is the only metric** — don't use loss or accuracy
- **5 minutes is wall clock** — excludes startup/compilation time
- **program.md is the lever** — iterate on this, not just train.py
