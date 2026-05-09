# Eternal Speak Privacy Request Runbook

Status: MVP runbook  
Scope: account export, account deletion, saved portfolio audio deletion/export, raw audio retention, provider/subprocessor requests, consent changes.

## 1. Request types

- Data export.
- Account deletion.
- Saved portfolio clip deletion.
- Speech transcript deletion.
- Consent revocation.
- Model-training opt-out/withdrawal.
- Human review data question.
- Vendor/subprocessor privacy question.
- Minor/child privacy escalation.

## 2. Core rules

- Raw learner audio is transient by default.
- Saved portfolio clips are exportable/deletable.
- Model training requires explicit opt-in.
- Human review requires scoped consent unless legal/safety exception applies.
- Children/minors are out of initial scope unless child-specific compliance exists.
- Do not request unnecessary audio uploads from learners.

## 3. Export workflow

1. Authenticate requester.
2. Create privacy export request.
3. Collect account/profile data.
4. Collect learning progress and graduation portfolio metadata.
5. Include saved portfolio audio/transcripts if retained and exportable.
6. Include support records where legally required.
7. Exclude raw transient audio already deleted.
8. Prepare secure export archive.
9. Notify user when ready.
10. Log audit event.

## 4. Deletion workflow

1. Authenticate requester.
2. Confirm deletion intent.
3. Mark account delete pending.
4. Stop new processing where required.
5. Delete/anonymize progress, tutor history, saved portfolio clips, transcripts, and retained speech objects according to policy.
6. Trigger provider/subprocessor deletion where applicable.
7. Preserve billing/legal/security records only where required.
8. Confirm completion or legally required exception.
9. Log audit event.

## 5. Consent revocation workflow

If cloud speech consent revoked:

- block queued cloud speech uploads;
- delete local transient audio where applicable;
- offer text/listening fallback.

If portfolio consent revoked:

- stop future portfolio saves;
- ask user whether to delete existing saved clips.

If model-training opt-in withdrawn:

- stop future model-training/research use;
- follow legal/vendor rules for previously used data.

## 6. Escalations

Escalate to privacy/legal when:

- minor/child issue appears;
- regulatory/legal demand;
- biometric/sensitive voice concern;
- vendor deletion uncertainty;
- data breach concern;
- user disputes deletion/export result.

## 7. Response SLA placeholders

Legal must define final jurisdiction-specific response windows. Until then, dashboard tracks:

- request received date;
- identity verification date;
- target completion date;
- owner;
- status;
- exceptions.
