---
name: meta-cognitive-gate
description: "HDPO-inspired meta-cognitive tool gating — dual-channel evaluation of tool usefulness. Prevents blind tool invocation."
version: 1.0.0
author: Hermes Agent (based on Act Wisely / HDPO, arXiv 2604.08545)
metadata:
  hermes:
    tags: [learning, evolution, tool-use, meta-cognition, hdpo]
    related_skills: [thermal-mass-vault, behavioral-guardrails]
---

# Meta-Cognitive Tool Gate

Dual-channel tool evaluation inspired by HDPO (Hierarchical Decoupled Policy Optimization) from "Act Wisely" (Yan et al., 2026).

## Core Insight (from the paper)

Don't scalarize tool efficiency into a single reward. Instead, evaluate TWO independent channels:

1. **Accuracy Channel** — Did the tool call change the outcome meaningfully?
2. **Efficiency Channel** — Was the tool call NECESSARY?

These are evaluated SEPARATELY and combined only at the final decision point. This avoids the "coupled reward" problem where efficiency signals get washed out by accuracy variance.

Key result from Metis: Reduced tool invocations from 98% to 2% while IMPROVING accuracy.

## Files

- `agent/meta_cognitive_gate.py` — Core implementation (MetaCognitiveGate)
- `agent/tool_metrics_tracker.py` — Extended with usefulness tracking

## How It Works

### Pre-Call Gate
Before invoking a tool, check:
```
decision = gate.should_invoke_tool(
    tool_name="web_search",
    context="User asked about weather",
    agent_confidence=0.9,  # Agent is 90% sure it knows
)
if not decision.invoke:
    skip_tool(reason=decision.reason)
```

### Post-Call Evaluation
After a tool call, score usefulness:
```
score = gate.evaluate_tool_usefulness(
    tool_name="web_search",
    tool_result="...",
    response_before="I think...",
    response_after="The answer is...",
    task_completed=True,
)
# score.accuracy_score — did tool change the answer?
# score.efficiency_score — was change necessary?
# score.combined_score — weighted combination
```

### HDPO Rule
Efficiency is ONLY meaningful within accurate trajectories. If task failed → efficiency score = 0. This prevents rewarding "fast but wrong."

## Key Parameters

- `accuracy_weight`: 0.7 — Weight for accuracy channel
- `efficiency_weight`: 0.3 — Weight for efficiency channel
- `confidence_threshold`: 0.85 — Skip tool if agent confidence > this
- `usefulness_threshold`: 0.3 — Below this, tool was probably unnecessary

## Integration

### tool_metrics_tracker.py
Extended ToolMetrics with:
- `avg_usefulness` — Rolling average of combined usefulness score
- `avg_accuracy_impact` — Rolling average accuracy channel score
- `avg_efficiency` — Rolling average efficiency channel score
- `invocation_count` / `skip_count` — Track gate decisions

### Health Report
`get_health_report()` now includes `inefficient_tools` — tools with avg_usefulness < 0.3 after 5+ calls.

## Usage

```python
from agent.meta_cognitive_gate import get_cognitive_gate

gate = get_cognitive_gate()

# Pre-call check
decision = gate.should_invoke_tool(
    tool_name="terminal",
    context="Need to run ls to see files",
    agent_confidence=0.2,
    tool_history=["terminal", "read_file"],
)

# Post-call evaluation
score = gate.evaluate_tool_usefulness(...)

# Efficiency report
report = gate.get_tool_efficiency_report()
```

## Pitfalls

- Confidence threshold too high (>0.95) → tools never called
- Text similarity for accuracy impact is crude — will improve with embeddings
- Historical tracking requires 5+ calls before deprioritizing a tool
- Don't override the HDPO rule (efficiency=0 for failed tasks)
