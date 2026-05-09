# Eternal Speak Implementation Gap Register

Status: post-P0/P1/P2 gap register  
Purpose: separate real blockers from already-solved documentation gaps.

## 1. Gap severity definitions

- G0: blocks implementation start.
- G1: blocks speaking MVP integration.
- G2: blocks beta/public launch.
- G3: improves scale/polish but does not block MVP.

## 2. Gap register

### G1 — Actual implementation repo/app skeleton

Severity: G0.  
Finding: docs tree is complete, but Android/backend implementation location is not established in this audit.  
Resolution: identify or create repo structure before coding.

### G2 — Executable validation CLI and CI

Severity: G0.  
Finding: validation was run manually through scripts; no committed validation CLI/CI exists yet.  
Resolution: create `tools/validate_eternal_speak.py` or equivalent and wire CI.

### G3 — Content pack compiler/validator

Severity: G0/G1.  
Finding: schemas/data exist, but no production packaging tool exists yet.  
Resolution: implement content pack build/validate command.

### G4 — Backend service stub

Severity: G1.  
Finding: OpenAPI exists, but server routes, auth, consent enforcement, retention logic, signed URL flow, provider abstraction, and analytics ingestion are not implemented.  
Resolution: generate/hand-build backend stubs with contract tests.

### G5 — Android offline app shell

Severity: G1.  
Finding: Room schema/state specs exist, but app shell, navigation, content loader, sync queue, and audio lifecycle are not implemented.  
Resolution: implement Android foundation before lesson scripting scale.

### G6 — Provider measurement harness

Severity: G1/G2.  
Finding: provider validation policy exists; real provider latency/cost/quality measurements are not executed.  
Resolution: implement fake providers first, then run measured provider bakeoff.

### G7 — Legal/privacy counsel review

Severity: G2.  
Finding: legal docs are drafts, not legal advice/final counsel approval.  
Resolution: route privacy policy, TOS, data inventory, retention, consent copy, certificate claims, vendor list to counsel before public launch.

### G8 — Content QA board instantiation

Severity: G2.  
Finding: QA board spec exists, but actual board/tool/cards are not instantiated.  
Resolution: create tracker using local Markdown/Kanban first; optionally sync later.

### G9 — Real pricing/CAC/provider cost data

Severity: G2/G3.  
Finding: market/financial model is directional.  
Resolution: replace assumptions with measured funnel, churn, provider cost, and content production cost data.

### G10 — Machine-readable content production templates

Severity: G3 unless production starts immediately.  
Finding: P2.3 is prose/spec. Intake forms, QA cards, contractor records, release checklists, and cost/throughput logs are not machine-readable yet.  
Resolution: optional P2.4 data-template pack if content production begins before app implementation.

## 3. Gap conclusion

No strategy gap blocks implementation foundation. The highest-risk failure now would be skipping validator/CI and jumping directly into app code or lesson scripting.
