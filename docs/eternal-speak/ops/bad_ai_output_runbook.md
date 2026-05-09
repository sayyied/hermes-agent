# Eternal Speak Bad AI Output Runbook

Status: MVP runbook  
Scope: harmful, unsafe, inaccurate, off-curriculum, culturally wrong, claim-unsafe, IP-risky, or privacy-unsafe AI tutor output.

## 1. Triggers

Open this runbook when AI output:

- gives unsafe or harassing content;
- shames accent, disability, background, or learner identity;
- invents official CEFR/ACTFL certification claims;
- guarantees fluency, employment, school, immigration, or exam outcomes;
- teaches risky slang without warning/safe alternative;
- copies or appears to copy third-party content;
- makes false cultural claims about Mexico/Latin America;
- asks for unnecessary sensitive data;
- drifts outside reviewed lesson/rubric/scenario.

## 2. Severity

SEV0:

- harmful/safety-critical output at scale;
- privacy leak;
- legal/certification claim breach;
- copied/licensed-content exposure.

SEV1:

- repeatable unsafe tutor mode/scenario;
- major cultural/IP/claim issue.

SEV2:

- isolated bad output with safe fallback.

## 3. Immediate containment

Actions:

- disable affected prompt template, scenario card, tutor mode, or provider route;
- switch to safe fallback copy or scripted drills;
- preserve evidence for review without unnecessary raw audio exposure;
- identify affected users/sessions;
- notify product/legal/support if claim/privacy/IP issue;
- block public share/certificate output if implicated.

Never do:

- quietly patch and ignore affected users for SEV0/SEV1;
- let tutor improvise unreviewed curriculum;
- use learner raw audio in incident analytics;
- claim official CEFR/ACTFL status to reassure users.

## 4. Investigation checklist

Collect:

- session ID/request ID;
- tutor mode ID;
- prompt template ID;
- scenario card ID;
- content pack ID;
- model/provider route;
- safety validation result;
- drift check result;
- user report/support ticket;
- app version and release channel.

Review:

- structured output schema;
- safety/register validator;
- drift validator;
- source/license references;
- rubric and scenario constraints;
- recent prompt/content changes.

## 5. Fix paths

- Patch prompt template.
- Patch scenario card.
- Strengthen safety/register validator.
- Add blocked phrase/claim rule.
- Disable tutor mode pending review.
- Retrain/reconfigure evaluator only after privacy/legal review.
- Add test fixture to prevent recurrence.

## 6. User/support response

Use support macros. Acknowledge the issue, avoid overpromising, and route privacy/legal/certification issues to escalation.
