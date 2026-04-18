---
name: mirofish
description: Multi-agent social simulation engine for predicting outcomes through swarm intelligence. Simulates AI agents with distinct personalities interacting in parallel digital worlds.
category: research
version: 1.0.0
author: Hermes Agent Framework
requirements:
  - python>=3.11
  - LLM API key (OpenAI-compatible)
  - Optional: Full MiroFish backend for advanced features
env_vars:
  - OPENAI_API_KEY
  - OPENAI_BASE_URL
  - LLM_MODEL_NAME
linked_files:
  scripts/mirofish: Main CLI entry point
  scripts/simple_simulation.py: Standalone simulator
  scripts/mirofish_client.py: HTTP client for backend
  references/mirofish_architecture.md: Architecture overview
---

# MiroFish Skill

Multi-agent social simulation engine that creates parallel digital worlds to predict outcomes of complex scenarios. Upload seed materials and watch AI agents with distinct personalities interact and evolve.

## Two Operating Modes

### Simple Mode (Default)
- **Requirements**: Just an LLM API key
- **How it works**: Direct LLM calls for agent simulation
- **Features**: Async agent generation, simulation rounds, report generation
- **Best for**: Quick predictions, testing scenarios, smaller simulations

### Full Mode (Optional)
- **Requirements**: MiroFish backend running on localhost:5001
- **How it works**: HTTP API to full OASIS-based backend
- **Features**: Zep memory graphs, Twitter + Reddit simulation, persistent storage
- **Best for**: Large-scale simulations, complex scenarios, deep agent interaction

## Quick Start

```bash
# Run a simulation (auto-selects best available mode)
mirofish simulate ~/scenario.txt --prompt "What happens next?"

# Force simple mode
mirofish simulate ~/scenario.txt --prompt "What happens next?" --simple

# Custom parameters
mirofish simulate ~/policy.md --prompt "Public reaction?" --rounds 20 --agents 50

# List past simulations
mirofish list

# View a report
mirofish report <simulation_id>
```

## Configuration

Set in `~/.hermes/.env`:

```
OPENAI_API_KEY=your_key
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL_NAME=gpt-4o
```

Auto-detects: `OPENAI_API_KEY`, `LLM_API_KEY`, `HERMES_LLM_API_KEY`

## Setting Up Full Mode (Optional)

To use the full OASIS-based backend:

```bash
# 1. Clone and setup MiroFish (already done at ~/projects/MiroFish)
cd ~/projects/MiroFish/backend
source .venv/bin/activate

# 2. Configure environment
cp .env.example .env
# Edit .env with your LLM and Zep Cloud keys

# 3. Start the backend
python run.py

# 4. In another terminal, run simulations
mirofish simulate ~/scenario.txt --prompt "..."
```

The skill will auto-detect the backend and use it when available.

## How It Works

1. **Seed Processing**: Parse document for context
2. **Agent Generation**: Create diverse AI personas
3. **Simulation**: Agents interact over N rounds
4. **Analysis**: LLM generates prediction report

## Architecture

- **Simple Mode**: Direct async LLM calls, no external dependencies
- **Full Mode**: OASIS (CAMEL-AI) + Zep Cloud + Flask backend

## Tips

- Start small: 5-10 rounds, 10-20 agents to test
- Larger simulations = richer emergent behavior
- Simple mode is faster and requires no setup
- Full mode provides persistent memory and deeper interaction

## Files

| File | Purpose |
|------|---------|
| `scripts/mirofish` | Main CLI - auto-detects mode |
| `scripts/simple_simulation.py` | Standalone simulator |
| `scripts/mirofish_client.py` | HTTP client for backend |
| `templates/sample_seed.txt` | Example scenario |
