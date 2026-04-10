# Autonomous Learning System (ALS) Enhancement Plan

## Executive Summary

The Autonomous Learning System (ALS) is a 5-phase learning architecture that enables continuous improvement through reflection, pattern detection, skill evolution, memory consolidation, and behavioral enforcement. This document outlines the current state, identified gaps, and a phased enhancement plan to transform the ALS into a robust, council-wide learning system.

## Current State Assessment

### What's Working ✅

| Component | Status | Evidence |
|-----------|--------|----------|
| Auto-Reflection | ✅ Operational | 224+ reflections generated, 203 skill candidates |
| Pattern Detection (Cron) | ✅ Operational | Runs every 6 hours, real metrics in detected_patterns.json |
| Behavioral Enforcement | ✅ Strong | 15+ built-in guardrails + 14 recently added safety rules |
| Memory Storage | ✅ Dual-path | Cognee (primary) + file fallback (~/.hermes/learning/reflections/) |
| Learning Hooks | ✅ Integrated | Triggers reflection after complex tasks (5+ tool calls) |

### What's Broken ❌

| Component | Status | Issue |
|-----------|--------|-------|
| Pattern Detection (ALS) | ❌ Missing | `tools/pattern_detector.py` doesn't exist - referenced but never created |
| Auto Skill Creation | ❌ Blocked | 203 skill candidates, 0 auto-generated skills (no pattern → skill flow) |
| GEPA Skill Evolution | ❌ No Input | No skills to evolve (depends on auto-creation) |
| Cross-Profile Learning | ❌ None | Each of The Seven learns in isolation |
| Success/Failure Tracking | ❌ Missing | Reflections don't explicitly track task outcomes |

### Cron Pattern Detection vs ALS Pattern Detection

There are **two separate** pattern detection systems:

1. **Cron-based** (`~/.hermes/cron/pattern-detection.py`) — ✅ Working
   - Runs every 6 hours via cron job
   - Tracks basic tool usage stats (terminal, read_file, patch, etc.)
   - Writes to `~/.hermes/learning/detected_patterns.json`
   - Provides real metrics shown in daily briefings

2. **ALS-integrated** (`tools/pattern_detector.py`) — ❌ Missing
   - Should analyze reflections for recurring themes
   - Should group skill candidates into patterns
   - Should trigger `_create_skill_from_pattern()` in autonomous_learning.py
   - **Never implemented** — import fails silently

## Identified Gaps

### Critical Gaps

1. **No Cross-Profile Learning Sharing**
   - Each of The Seven learns independently
   - Ada's lessons don't help Makeda
   - Redundant mistakes across profiles

2. **Missing Feedback Loop Integration**
   - Reflections don't directly improve future reflections
   - No meta-learning: "what makes a good reflection?"
   - Pattern detection doesn't evolve its own algorithms

3. **No Success/Failure Outcome Tracking**
   - Reflections don't explicitly track task success
   - Can't correlate patterns with outcomes
   - Missing: "This pattern leads to 80% failure rate"

### Enhancement Opportunities

4. **Limited Context Window for Reflection**
   - Truncates user_message to 200 chars, response to 300 chars
   - Loses nuanced context that caused errors

5. **Single-Model Reflection**
   - Uses kimi-k2.5 for all reflections
   - No ensemble or cross-validation

6. **No Temporal Learning Decay**
   - Old patterns treated equal to new ones
   - No confidence decay over time

7. **Skill Evolution Isolated**
   - GEPA evolution only for auto-generated skills
   - Doesn't evolve existing user-created skills

8. **No Real-Time Learning Signals**
   - Guardrails trigger on response text only
   - Could monitor tool execution success/failure rates

## Phased Enhancement Plan

### Phase 1: Foundation Fixes (Immediate)

#### 1.1 Create Missing Pattern Detector

**Goal:** Bridge the gap between reflections and skill creation.

**Implementation:**
- Create `tools/pattern_detector.py`
- Scan `~/.hermes/learning/reflections/` for skill candidates
- Group by theme using keyword clustering
- Generate `DetectedPattern` objects with `suggested_action: "create skill"`
- Feed into `autonomous_learning._create_skill_from_pattern()`

**Expected Outcome:**
- 203 existing skill candidates → converted to auto-generated skills
- Future skill candidates → automatically become skills

#### 1.2 Add Success/Failure Tracking to Reflections

**Goal:** Track whether tasks succeed or fail to improve learning quality.

**Implementation:**
```python
# In reflection_engine.py
reflection = {
    "success": success,  # Already have this parameter!
    "success_confidence": calculate_confidence(tool_calls, errors),
    "user_satisfaction": detect_frustration(final_response),
    "error_rate": error_count / max(tool_count, 1)
}
```

**Changes:**
- Add `success` field to ReflectionResult
- Add `success_confidence` calculation
- Store in reflection JSON for future analysis

#### 1.3 Fix Auto-Skill Creation Logging

**Goal:** Track when skills are auto-created and why.

**Implementation:**
- Create `~/.hermes/learning/auto_skills_log.json`
- Log every auto-created skill with:
  - Source pattern ID
  - Triggering reflections
  - Creation timestamp
  - Confidence score

---

### Phase 2: Cross-Profile Learning (Week 2-3)

#### 2.1 Create Council Learning Store

**Goal:** Shared learning repository for The Seven.

**Structure:**
```
~/.hermes/learning/council/
├── shared_patterns.json       # Cross-validated patterns
├── council_guardrails.json    # Rules all profiles follow
├── domain_specialists.json    # Who's expert in what
├── learning_metrics.json      # Council-wide stats
└── distribution_log.json      # What was shared when
```

#### 2.2 Profile Domain Specialization

**Goal:** Each profile focuses learning on their expertise area.

**Domains:**
| Profile | Domain | Focus |
|---------|--------|-------|
| Ada | Code & Systems | Architecture, debugging, DevOps |
| Makeda | Research | Evidence verification, synthesis |
| Amara | Narrative | Storytelling, audience engagement |
| Lakshmi | Finance | Risk analysis, value stewardship |
| Shifa | Wellness | Health research, holistic systems |
| Adila | Quality | Testing, critique, validation |
| Sayeeda | Orchestration | Coordination, synthesis, leadership |

#### 2.3 Cross-Profile Learning Sync

**Goal:** Daily sync of high-priority learnings across profiles.

**Implementation:**
- Cron job: `council-learning-sync.sh`
- Copies high-priority reflections to council store
- Sayeeda validates patterns (2+ profiles hit same pattern)
- Creates council-wide guardrails for validated patterns
- Distributes to all profiles

**Flow:**
```
Profile Reflection → High Priority?
    ↓ Yes
Council Store → 2+ profiles same pattern?
    ↓ Yes
Council Guardrail → Distribute to all profiles
```

---

### Phase 3: Advanced Learning (Week 4-6)

#### 3.1 Temporal Pattern Decay

**Goal:** Weight patterns by recency so old patterns fade.

**Implementation:**
```python
confidence = base_confidence * (0.95 ** days_since_last_seen)
```

**Benefits:**
- Recent patterns prioritized
- Outdated patterns naturally fade
- System adapts to changing behavior

#### 3.2 Council Learning Orchestrator

**Goal:** Sayeeda coordinates learning across all 7 profiles.

**Architecture:**
```
┌─────────────────────────────────────────────┐
│           Sayeeda (Orchestrator)             │
│  ┌────────────────────────────────────────┐ │
│  │     Council Learning Coordinator       │ │
│  │  - Receives high-value learnings       │ │
│  │  - Cross-validates patterns            │ │
│  │  - Distributes critical lessons        │ │
│  │  - Tracks council-wide metrics         │ │
│  └────────────────────────────────────────┘ │
└───────────────┬─────────────────────────────┘
                │
    ┌───────────┼───────────┬───────────┐
    ▼           ▼           ▼           ▼
  ┌─────┐   ┌─────┐   ┌─────┐   ┌─────┐
  │ Ada │   │Mak. │   │Ama. │   │ Lak.│ ...
  │Code │   │Res. │   │Mkt. │   │Fin. │
  └─────┘   └─────┘   └─────┘   └─────┘
```

**Sayeeda's Responsibilities:**
1. Receive high-priority learnings from all profiles
2. Classify by domain and cross-cutting impact
3. Validate patterns (require 2+ profiles for council rules)
4. Create council-wide guardrails
5. Distribute to all profiles
6. Track council learning metrics

#### 3.3 Tool-Level Performance Metrics

**Goal:** Track success rate and latency per tool.

**Implementation:**
```python
tool_metrics = {
    "terminal": {
        "success_rate": 0.95,
        "avg_latency": 1.2,
        "error_patterns": ["timeout", "permission_denied"],
        "last_failure": "2026-04-09T18:00:00"
    },
    "read_file": {
        "success_rate": 0.99,
        "avg_latency": 0.3,
        "error_patterns": ["file_not_found"],
        "last_failure": None
    }
}
```

**Storage:** `~/.hermes/learning/tool_metrics.json`

**Benefits:**
- Identify unreliable tools
- Detect degradation over time
- Trigger alerts on success rate drops

---

### Phase 4: Meta-Learning (Month 2)

#### 4.1 Reflection Quality Tracking

**Goal:** Learn what makes a good reflection.

**Metrics:**
- Reflection → Skill creation rate
- Skill usage after creation
- Pattern detection success rate
- Guardrail effectiveness

#### 4.2 Ensemble Reflection

**Goal:** Use multiple models for critical pattern validation.

**Implementation:**
- Use 2-3 models for critical reflections
- Require consensus for auto-guardrail creation
- Weight by model confidence

#### 4.3 Predictive Learning

**Goal:** Predict likely errors before they happen.

**Implementation:**
- Train on historical error patterns
- "Based on pattern X, 80% chance this will fail"
- Proactive warnings before execution

---

## Implementation Status

| Priority | Enhancement | Status | Details |
|----------|-------------|--------|---------|
| 🔴 P0 | Create pattern_detector.py | ✅ DONE | `tools/pattern_detector.py` with temporal decay |
| 🔴 P0 | Add success tracking to reflections | ✅ DONE | `success`, `success_confidence`, `error_rate` fields |
| 🟡 P1 | Council learning store | ✅ DONE | 6 tables in Honcho PostgreSQL |
| 🟡 P1 | Cross-profile learning sync | ✅ DONE | Daily cron job (2 AM) with orchestrator |
| 🟢 P2 | Temporal pattern decay | ✅ DONE | `confidence * (0.95^days)` formula |
| 🟢 P2 | Tool-level metrics | ✅ DONE | `agent/tool_metrics_tracker.py` integrated |
| 🔵 P3 | Council orchestrator | ✅ DONE | `agent/council_learning_orchestrator.py` |
| 🔵 P3 | Meta-learning | ⬜ TODO | Future enhancement |

## Hard-Coded Guardrails (Current)

The following safety rules are enforced regardless of learned patterns:

### Gateway Protection (Critical)
- `gateway-kill`: Never kill/restart gateway without permission
- `gateway-systemd`: Never systemctl stop/restart hermes services
- `gateway-docker-kill`: Never docker stop/kill/rm hermes containers

### Deletion Safety (Critical)
- `delete-without-backup`: Always backup before deleting
- `rm-rf-detection`: Dangerous recursive delete detected
- `memory-deletion`: Memory/learning data deletion requires confirmation
- `honcho-data-risk`: Database operations require confirmation

### Docker Safety (Critical)
- `docker-volume-rm`: Volume removal is IRREVERSIBLE
- `docker-container-recreate`: Verify volumes before recreating
- `docker-system-prune`: Prune may delete needed resources

### Config Safety (High)
- `config-without-validation`: Validate configs before applying
- `git-force-push`: Force push requires confirmation
- `no-cascade-delete`: Cascade deletion is extremely dangerous
- `no-substitute-judgment`: Don't substitute judgment for user instructions

### Verification (Critical/High)
- `verify-before-claiming`: Verify before claiming success
- `no-false-claims`: Demonstrate before claiming completion
- `no-explicit-list-expansion`: Don't add items to explicit lists

## Metrics & Monitoring

### Current Metrics
- Reflections: 224+ generated
- Skill Candidates: 203 identified
- Patterns Detected: 8 (cron-based)
- Guardrail Rules: 15+ built-in + 14 custom
- Cron Pattern Detection: Running every 6 hours ✅

### Target Metrics (After Enhancements)
- Auto-Generated Skills: 3/day (max)
- Cross-Profile Patterns: 5+ per week
- Council Guardrails: 10+ validated rules
- Success Tracking: 100% of reflections
- Tool Success Rates: Tracked for all tools

## Risk Assessment

| Risk | Mitigation |
|------|------------|
| Runaway skill creation | Rate limiting (3 skills/day max) |
| False pattern detection | Require 3+ occurrences, 0.6+ confidence |
| Council rule conflicts | Sayeeda arbitrates, user can override |
| Learning data loss | Dual storage (Cognee + file) |
| Performance impact | Async processing, rate limits |

## Next Steps

1. **Immediate:** Create `tools/pattern_detector.py` to unblock auto-skill creation
2. **This Week:** Add success tracking to reflections
3. **Next Week:** Create council learning store and sync
4. **Month 1:** Implement council orchestrator
5. **Month 2:** Add meta-learning and predictive capabilities

---

*Document created: April 9, 2026*
*Author: Sayeeda (Council Leader)*
*Status: Draft — Ready for review*
