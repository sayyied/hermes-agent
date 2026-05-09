# Eternal Speak Vendor/Subprocessor Checklist

Status: launch checklist; complete one row/section per vendor before beta.

## 1. Required vendor categories

Complete review for every provider in these categories:

- STT / speech recognition;
- TTS / voice generation;
- pronunciation/intelligibility scoring;
- LLM / AI tutor;
- analytics;
- crash reporting;
- payments/subscriptions;
- hosting;
- object storage/CDN;
- email/notifications;
- support/helpdesk;
- human review/assessment contractors;
- security/monitoring;
- experimentation/feature flags if used.

## 2. Per-vendor checklist template

Vendor name:

Category:

Product/system used:

Data sent:

- raw audio: yes/no
- transcripts: yes/no
- tutor messages: yes/no
- learner profile/progress: yes/no
- device diagnostics: yes/no
- payment data: yes/no
- support attachments: yes/no

Purpose:

Retention by vendor:

Training/default-use policy:

- vendor trains on our data by default: yes/no/unknown
- opt-out available: yes/no/unknown
- contract blocks training: yes/no/unknown
- Eternal Speak model-training opt-in required for learner voice data: yes

Security review:

- DPA available;
- subprocessors listed;
- encryption in transit;
- encryption at rest;
- access controls;
- incident notification terms;
- data region options;
- deletion API/process;
- SOC2/ISO/security docs if available.

Launch decision:

- approved;
- approved with limits;
- blocked;
- needs legal review;
- needs technical review;
- needs privacy review.

## 3. Speech/AI provider hard gates

A provider is blocked for production speech/AI unless:

- provider keys stay server-side;
- retention behavior is known;
- model training behavior is known and controlled;
- DPA/privacy terms are reviewed;
- deletion/export impact is understood;
- cost and latency can be monitored;
- provider output will not be graduation-authoritative without calibration/human review;
- native-likeness/accent-origin detection claims are not inferred from provider marketing alone.

## 4. Human review contractor gates

Human reviewers require:

- confidentiality terms;
- minimum necessary access;
- reviewer training on accent fairness and Mexican-first content standards;
- policy against copying/exporting learner recordings;
- escalation path for minors, safety, privacy, copyright, or harassment cases;
- revocation/offboarding process.
