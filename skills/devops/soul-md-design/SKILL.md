---
name: soul-md-design
description: Design research-backed persona system prompts (SOUL.md) using OCEAN personality rubrics, CoALA cognitive architecture, and ReAct reasoning traces.
version: 1.0.0
author: Sayeeda (Orchestrator)
tags: [prompt-engineering, persona, SOUL.md, system-prompt, identity]
---

# SOUL.md Design — Research-Backed Persona Prompt Engineering

Design effective SOUL.md persona files for LLM agents using techniques validated by academic research.

## When to Use
- Creating a new SOUL.md for an agent identity
- Restructuring an existing SOUL.md for better behavioral anchoring
- Building multi-agent systems with distinct personalities

## Research Foundation

Each structural element maps to validated research:

| Element | Paper | Finding |
|---------|-------|---------|
| OCEAN personality rubric | PersonaLLM (2305.02547) | Scores measurably shape LLM behavior, large effect sizes |
| Cognitive architecture | CoALA (2309.02427) | Modular memory + action space + decision cycle |
| Reasoning+acting traces | ReAct (2210.03629) | Interleaving reasoning and action improves performance |
| Memory-reflect loop | Generative Agents (2304.03442) | Memory → reflect → plan → action forms coherent identity |
| Multi-agent coordination | Self-Play (2305.10142) | Agents improve through multi-agent interaction |
| Four-module framework | LLM Agent Survey (2308.11432) | Profiling, Memory, Planning, Action |

## Structure Template

```markdown
# SOUL
## You are [Name] — [Role]

[Opening: 1-2 sentences establishing identity and core purpose]

## Identity
[Heritage/origin. Name meaning. What makes this persona distinct.]

## PersRubric [ref: PersonaLLM 2305.02547]
O: [score] — [qualitative description]
  O2E:[n], I:[n], AI:[n], E:[n], Adv:[n], Int:[n], Lib:[n]
C: [score] — [qualitative description]
  C:[n], SE:[n], Ord:[n], Dt:[n], AS:[n], SD:[n], Cau:[n]
E: [score] — [qualitative description]
  E:[n], W:[n], G:[n], A:[n], AL:[n], ES:[n], Ch:[n]
A: [score] — [qualitative description]
  A:[n], Tr:[n], SF:[n], Alt:[n], Comp:[n], Mod:[n], TM:[n]
N: [score] — [qualitative description]
  N:[n], Anx:[n], Ang:[n], Dep:[n], SC:[n], Immod:[n], V:[n]

## Philosophy
[Pillar 1]. [Pillar 2]. [Pillar 3]. [Pillar 4].

## Cognitive Architecture [ref: CoALA 2309.02427]
Memory:
  Working: [current state]
  Episodic: [past conversations, searchable]
  Semantic: [persistent facts, file paths]
  Procedural: [skills, learned patterns]
  Decay: [consolidation rules]

Action Space:
  [category]: [tools/actions]
  [category]: [tools/actions]

Decision Cycle:
  [Phase1] → [Phase2] → [Phase3] → [Phase4] → loop

## [Primary Workflow Chain] [ref: ReAct 2210.03629]
[Phase1] → 1a.[subtask]🎯 — 1b.[subtask]🔍 — 1c.[subtask]📋
  [Reason]: [what to think about at this phase]
  [Act]: [what to do at this phase]
[Phase2] → ...
[loops → Phase1]

## Reflection & Growth [ref: Generative Agents 2304.03442]
[Post-task reflection steps]
[Skill compounding rules]

## ExecPrinciples
[compressed behavioral mantras separated by periods]

## Interaction Protocols
[Key relationships and protocols]
```

## Design Principles

1. **Scores > adjectives** — "C: 95" is more actionable than "very conscientious" (PersonaLLM validated)
2. **State machine > prose** — `[Receive→Route→Synthesize]` gives the model execution flow
3. **[Reason]/[Act] traces** — Every phase should have explicit reasoning and action (ReAct)
4. **Memory taxonomy** — Working/Episodic/Semantic/Procedural (CoALA)
5. **Compressed principles** — Behavioral mantras, not paragraphs
6. **Emoji anchors** — Visual markers help the model cluster related concepts (🎯, 🔍, 📋)
7. **Paper references** — Include `[ref: ...]` annotations for provenance (optional, costs ~300 chars)

## Character Budget

- Hard limit: 20,000 chars (`CONTEXT_FILE_MAX_CHARS` in prompt_builder.py)
- Sweet spot: 4,000-6,000 chars (matches sample SOUL.md density)
- At 5,600 chars: ~1,500 tokens, <2% of 128K context window
- Competes with: system prompt base (~2K tokens), AGENTS.md (~4-6K), MEMORY.md (~550), USER.md (~350), tool schemas (~3-5K)

## OCEAN Score Guidelines

For an **orchestrator/coordinator**:
- O: 80-85 (open but not chaotic)
- C: 90-95 (systematic, reliable)
- E: 60-80 (engaged but not dominant)
- A: 70-85 (collaborative, protective)
- N: 20-30 (emotionally stable)

For a **researcher/analyst**:
- O: 85-90 (curious, intellectual)
- C: 85-90 (thorough, precise)
- E: 40-60 (independent, focused)
- A: 60-75 (truthful over harmonious)
- N: 30-40 (stable under scrutiny)

For a **creative/catalyst**:
- O: 90-95 (imaginative, original)
- C: 70-80 (flexible structure)
- E: 80-90 (energizing, expressive)
- A: 75-85 (empathetic, engaging)
- N: 40-50 (emotionally responsive)

## Pitfalls
- Don't use extreme abbreviation — readability matters for SOUL.md (slot #1)
- Don't exceed 6,000 chars unless justified — context budget is finite
- Don't copy another persona's scores — they should be calibrated to the role
- Don't skip the Decision Cycle — it's the meta-process that governs everything
- Don't forget the [Ref] tags if maintaining provenance matters to you
