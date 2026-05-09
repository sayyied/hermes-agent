# Eternal Speak Content Rollback Runbook

Status: MVP runbook  
Scope: content pack rollback for IP/source/license issues, bad pedagogy, broken manifests, checksum failures, unsafe cultural/slang content, and claim-risky assets.

## 1. Triggers

Open this runbook when:

- source/license status becomes blocked/questionable/pending;
- copied third-party content is discovered;
- checksum or manifest corruption appears;
- unreviewed slang/culture content ships;
- certificate/share copy makes unsafe claims;
- content causes widespread app crash or lesson blocker;
- native reviewer flags serious Mexican Spanish/cultural issue.

## 2. Severity

SEV0:

- copyright/IP breach;
- official certification/legal claim breach;
- harmful cultural/slang content at scale.

SEV1:

- broken active content pack blocking lessons;
- major assessment/rubric issue.

SEV2:

- isolated lesson/content defect with workaround.

## 3. Immediate containment

- Mark content pack `blocked` or `rollback_required` server-side.
- Stop signed downloads for blocked pack.
- Invalidate manifest cache/CDN if necessary.
- Push config forcing Android rollback to prior safe pack.
- Disable affected tutor scenarios/prompts.
- Preserve learner progress and portfolio evidence.
- Notify support with approved copy.

## 4. Rollback checklist

- Identify content_pack_id/version.
- Identify affected lesson_shell_ids/assets/scenario cards/rubrics.
- Confirm source/license status.
- Confirm previous safe version exists.
- Test rollback on Android local cache.
- Verify progress links still resolve.
- Verify SRS and portfolio evidence not deleted.
- Verify blocked pack cannot reactivate offline.

## 5. Fix path

- Remove copied/questionable content.
- Replace with original/licensed content.
- Re-run native Mexican Spanish review.
- Re-run source/license review.
- Re-run originality checklist.
- Rebuild manifest/checksums.
- Release new pack version.
- Monitor error/support metrics.

## 6. User-facing copy

“Some lesson content is being updated. Your progress is safe. Downloaded lessons may refresh before you continue.”

For IP/legal issues, do not mention details publicly without legal approval.
