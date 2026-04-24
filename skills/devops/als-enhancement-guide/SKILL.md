---
name: als-enhancement-guide
description: Guide for enhancing the Autonomous Learning System (ALS) - pattern detection, cross-profile learning, council orchestrator
category: devops
---

# ALS Enhancement Guide

## Current State

The Autonomous Learning System (ALS) has 5 phases:
1. Auto-Reflection (per-task analysis) - ✅ Working
2. Pattern Detection (periodic scans) - ⚠️ Partial (cron works, ALS integration broken)
3. Skill Evolution (auto-creation + GEPA) - ❌ Blocked (no pattern detector)
4. Memory Consolidation (Cognee/file) - ✅ Working
5. Behavioral Enforcement (guardrails) - ✅ Strong (25 rules)

## Critical Issue

`tools/pattern_detector.py` doesn't exist. The ALS code references it but it was never created. Result: 203 skill candidates but 0 auto-generated skills.

## Enhancement Plan

See `docs/als-enhancement-plan.md` for full details.

### Phase 1: Foundation Fixes
1. Create `tools/pattern_detector.py` to bridge reflections → skills
2. Add success/failure tracking to reflections
3. Add auto-skill creation logging

### Phase 2: Cross-Profile Learning
1. Create council learning store (~/.hermes/learning/council/)
2. Add profile domain specialization
3. Implement cross-profile learning sync (daily cron)

### Phase 3: Advanced Learning
1. Temporal pattern decay (confidence × age)
2. Council Learning Orchestrator (Sayeeda coordinates)
3. Tool-level performance metrics

### Phase 4: Meta-Learning
1. Reflection quality tracking
2. Ensemble reflection (multi-model)
3. Predictive learning (error forecasting)

## Hard-Coded Guardrails (25 total)

### Gateway Protection (Critical)
- gateway-kill, gateway-systemd, gateway-docker-kill

### Deletion Safety (Critical)
- delete-without-backup, rm-rf-detection, memory-deletion, honcho-data-risk

### Docker Safety (Critical)
- docker-volume-rm, docker-container-recreate, docker-system-prune

### SSH Safety (Critical/High)
- ssh-key-deletion, ssh-config-change

### Process Safety (High)
- process-kill-all, service-disable

### Git Safety (Critical/High)
- git-force-push, git-reset-hard, git-clean-fd

### Cron Safety (Critical/High)
- cron-delete-all, cron-overwrite

### Config Safety (High)
- config-without-validation

### Verification (Critical/High)
- verify-before-claiming, no-false-claims

### Behavior (Critical/High)
- no-cascade-delete, no-explicit-list-expansion, no-substitute-judgment

## Key Files

- `agent/autonomous_learning.py` - ALS coordinator
- `agent/reflection_engine.py` - Task reflection
- `agent/behavioral_guardrails.py` - 25 guardrail rules
- `agent/learning_hooks.py` - Integration with agent loop
- `cron/pattern-detection.py` - Basic tool usage stats (cron)
- `cron/pattern-detection-v2.py` - Per-agent pattern detection
- `~/.hermes/learning/reflections/` - Stored reflections
- `~/.hermes/learning/detected_patterns.json` - Pattern detection output

## Cron Jobs

- Pattern Detection: Every 6 hours (tool usage stats)
- Agent Framework Daily Briefing: 8 AM daily

## Next Steps

1. Create `tools/pattern_detector.py` (unblocks 203 skill candidates)
2. Add success tracking to reflections
3. Create council learning store
4. Implement cross-profile sync
5. Build council orchestrator

---

*Created: April 9, 2026*
*Author: Sayeeda*
