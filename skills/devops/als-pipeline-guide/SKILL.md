---
name: als-pipeline-guide
description: Complete ALS pipeline implementation guide - pattern detection, skill creation, Honcho integration, GEPA evolution
category: devops
version: 1.1
---

# ALS Pipeline Implementation Guide

## Status: ✅ OPERATIONAL (with GEPA evolution)

The Autonomous Learning System (ALS) is fully operational with:
- Pattern detection (with temporal decay)
- Skill creation from reflections
- Honcho PostgreSQL integration
- Success tracking in reflections
- Hard-coded guardrails (25 rules)
- Cross-profile council learning (daily 2 AM)
- **GEPA evolutionary optimization** (daily 4 AM)

## Architecture

```
Task Completed
     ↓
Reflection Engine (triggers on 5+ tool calls or errors)
     ↓                    ↓
Store in Honcho     Queue for GEPA (if skill_candidate)
     ↓                    ↓
Pattern Detector    GEPA Optimization (nightly 4 AM)
     ↓                    ↓
ALS Coordinator     Evolved skill + performance diff
     ↓                    ↓
Create Skills ←────────────┘
     ↓
Behavioral Enforcement (25 hard-coded rules)
     ↓
Council Sync (daily 2 AM) → Cross-profile patterns → Guardrails
     ↓
Distribute to all 7 profiles
```

## Key Components

### 1. Reflection Engine (`agent/reflection_engine.py`)
- Generates reflections after tasks (5+ tool calls or errors)
- **Success tracking**: success, success_confidence, error_rate
- Stores in Honcho (primary) + file backup
- **Triggers GEPA queue** when `skill_candidate: true`
- 259+ reflections in Honcho

### 2. Learning Hooks (`agent/learning_hooks.py`)
- `on_conversation_complete` — post-task reflection trigger (**must be wired in run_agent.py**)
- `on_response_generate` — behavioral guardrails on every response
- Both must be imported AND called in run_agent.py's `run_conversation()` method
- See `integration-guardrails` skill for how to verify wiring

### 3. Council Learning Orchestrator (`agent/council_learning_orchestrator.py`)
- Daily cron at 2 AM
- Collects reflections from all 7 profiles
- Detects cross-profile patterns (2+ profiles, 0.6+ confidence)
- Creates council guardrails
- Distributes to all profiles via Honcho

### 4. GEPA Bridge (`agent/gepa_bridge.py`)
- Connects ALS to hermes-agent-self-evolution (DSPy + GEPA)
- `queue_skill_for_evolution()` — queues skill candidates
- `run_evolution_batch()` — runs GEPA optimization
- `sync_new_skills_to_gepa()` — copies skills between directories
- Daily cron at 4 AM, processes up to 2 candidates per batch

### 5. Honcho Integration
- 6 learning tables in PostgreSQL
- reflections, council_patterns, council_guardrails, tool_metrics, learning_sync_log, domain_specialists
- Messages API for overflow storage

### 6. Behavioral Guardrails (`agent/behavioral_guardrails.py`)
- **25 hard-coded regex rules** (CANNOT be circumvented)
- Runs on EVERY response via `learning_hooks.py`
- Categories: Gateway, Deletion, Docker, SSH, Process, Git, Cron, Config, Verification

### 7. Integration Guardrails (`agent/integration_guardrails.py`)
- **13 checks** verifying all components are wired together
- Catches silent failures where files exist but aren't integrated
- Runs in daily briefing (8 AM)
- See `integration-guardrails` skill for details

## Cron Jobs

| Job | Schedule | Purpose |
|-----|----------|---------|
| Pattern Detection | Every 6 hours | Tool usage stats |
| Council Learning Sync | Daily 2 AM | Cross-profile patterns |
| GEPA Skill Evolution | Daily 4 AM | Evolve queued skill candidates |
| Daily Briefing | Daily 8 AM | Full system health + GEPA status |

## Hard-Coded Guardrails (25 Rules)

### Critical Rules
- gateway-kill, gateway-systemd, gateway-docker-kill
- rm-rf-detection, docker-volume-rm, memory-deletion, honcho-data-risk
- git-force-push, git-reset-hard, git-clean-fd
- cron-delete-all

### High Rules
- delete-without-backup, docker-container-recreate, docker-system-prune
- ssh-key-deletion, ssh-config-change
- process-kill-all, service-disable
- config-without-validation, cron-overwrite
- no-cascade-delete, no-explicit-list-expansion, no-substitute-judgment

### Verification Rules
- verify-before-claiming, no-false-claims

## Files

- `tools/pattern_detector.py` - Pattern detection with temporal decay
- `agent/reflection_engine.py` - Reflection generation with success tracking
- `agent/learning_hooks.py` - Pipeline integration (wires both hooks)
- `agent/council_learning_orchestrator.py` - Cross-profile sync
- `agent/behavioral_guardrails.py` - 25 hard-coded rules
- `agent/integration_guardrails.py` - Wiring verification (13 checks)
- `agent/gepa_bridge.py` - ALS → GEPA bridge
- `agent/tool_metrics_tracker.py` - Tool performance tracking
- `migrations/001_learning_tables.sql` - Honcho tables
- `~/.hermes/scripts/evolution-assess.py` - Learning data assessment

## Related Skills
- `integration-guardrails` — verifies all wiring is connected
- `self-evolution` — GEPA + ALS self-improvement loop
