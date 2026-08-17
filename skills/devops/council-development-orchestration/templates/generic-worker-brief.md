# Generic Worker Brief

Objective: <one bounded task>
Repository/worktree: <absolute path or isolated copy>
Candidate identity: <commit and candidate ID>
Acceptance IDs: <IDs this work may inform>

Allowed mutable paths:
- <exact paths, one owner only>

Read-only inputs:
- <exact files/interfaces>

Forbidden:
- every path not listed as mutable;
- crossing a shared-interface boundary without stopping;
- credentials, providers, gateways, permissions, cron, systemd, autostart, destructive or public actions;
- claiming to be a named Council member;
- declaring a domain, capability, product, phase, or final candidate complete.

Expected deliverable:
- <inspection, patch, test result, or artifact>

Checks to run:
- <exact commands>

Compact return fields:
1. Files inspected or changed
2. Findings or patch reference
3. Assumptions
4. Commands actually run, exit codes, and results
5. Artifact references
6. Unresolved risks or blockers

Stop conditions:
- required work crosses mutable-path ownership;
- input/interface contract is ambiguous or changed;
- candidate identity drifts;
- a protected action is required.
