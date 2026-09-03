"""CLI subcommand: `hermes curator <subcommand>`.

Thin shell around agent/curator.py, tools/skill_usage.py, and the independent
read-only skill inventory. Renders status, inventory, usage, and lifecycle
commands.

This module intentionally has no side effects at import time — main.py wires
the argparse subparsers on demand.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


def _fmt_ts(ts: Optional[str]) -> str:
    if not ts:
        return "never"
    try:
        dt = datetime.fromisoformat(ts)
    except (TypeError, ValueError):
        return str(ts)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    delta = datetime.now(timezone.utc) - dt
    secs = int(delta.total_seconds())
    if secs < 60:
        return f"{secs}s ago"
    if secs < 3600:
        return f"{secs // 60}m ago"
    if secs < 86400:
        return f"{secs // 3600}h ago"
    return f"{secs // 86400}d ago"


def _print_unmanaged_summary() -> None:
    """Report curation-eligible skills that carry no provenance marker.

    A skill only becomes curator-managed once ``created_by: agent`` lands on
    its usage record, which happens ONLY for background-review creations.
    Skills predating that marker, plus every foreground
    ``skill_manage(create)``, are eligible but unmanaged — no automatic
    transition ever considers them. Printing just the managed count made a
    large library look fully curated while a big slice was untouchable.
    """
    from tools import skill_usage

    try:
        unmanaged = skill_usage.unmanaged_report()
    except Exception:
        return
    if not unmanaged:
        return
    legacy = sum(1 for r in unmanaged if not r.get("has_provenance_key"))
    foreground = len(unmanaged) - legacy
    print(f"\nunmanaged (no provenance marker): {len(unmanaged)} total")
    print(f"  pre-dates marker    {legacy}")
    print(f"  foreground-created  {foreground}")
    print(
        "  never auto-staled or archived — "
        "`hermes curator adopt <name>` hands one over"
    )


def _cmd_status(args) -> int:
    from agent import curator
    from tools import skill_usage

    state = curator.load_state()
    enabled = curator.is_enabled()
    paused = state.get("paused", False)
    last_run = state.get("last_run_at")
    summary = state.get("last_run_summary") or "(none)"
    runs = state.get("run_count", 0)

    status_line = (
        "ENABLED" if enabled and not paused else
        "PAUSED" if paused else
        "DISABLED"
    )
    print(f"curator: {status_line}")
    print(f"  runs:           {runs}")
    print(f"  last run:       {_fmt_ts(last_run)}")
    # Summary may be multi-line when the curator archived skills (the rename
    # map gets appended as `name → umbrella` lines). Indent continuation
    # lines so the block reads as one logical field.
    if "\n" in summary:
        first, *rest = summary.splitlines()
        print(f"  last summary:   {first}")
        for line in rest:
            print(f"                  {line}")
    else:
        print(f"  last summary:   {summary}")
    _report = state.get("last_report_path")
    if _report:
        suffix = "" if Path(_report).exists() else " (missing)"
        print(f"  last report:    {_report}{suffix}")
    _ih = curator.get_interval_hours()
    _interval_label = (
        f"{_ih // 24}d" if _ih % 24 == 0 and _ih >= 24
        else f"{_ih}h"
    )
    print(f"  interval:       every {_interval_label}")
    print(f"  stale after:    {curator.get_stale_after_days()}d unused")
    print(f"  archive after:  {curator.get_archive_after_days()}d unused")
    print(
        f"  consolidate:    {'on' if curator.get_consolidate() else 'off'}"
        f"{'' if curator.get_consolidate() else ' (prune-only; LLM merge pass opt-in)'}"
    )

    rows = skill_usage.curated_report()
    if not rows:
        print("\nno curator-managed skills")
        _print_unmanaged_summary()
        return 0

    by_state = {"active": [], "stale": [], "archived": []}
    pinned = []
    agent_count = 0
    bundled_count = 0
    for r in rows:
        state_name = r.get("state", "active")
        by_state.setdefault(state_name, []).append(r)
        if r.get("pinned"):
            pinned.append(r["name"])
        prov = r.get("provenance", "agent")
        if prov == "agent":
            agent_count += 1
        elif prov == "bundled":
            bundled_count += 1

    print(f"\ncurator-managed skills: {len(rows)} total  "
          f"(agent-created={agent_count}  bundled={bundled_count})")
    for state_name in ("active", "stale", "archived"):
        bucket = by_state.get(state_name, [])
        print(f"  {state_name:10s} {len(bucket)}")

    if pinned:
        print(f"\npinned ({len(pinned)}): {', '.join(pinned)}")

    # Surface the curation blind spot on the managed path too.
    _print_unmanaged_summary()

    # Show top 5 least-recently-active skills. Views and edits are activity too:
    # curator should not report a skill as "never used" right after skill_view()
    # or skill_manage() touched it.
    active = sorted(
        by_state.get("active", []),
        key=lambda r: r.get("last_activity_at") or r.get("created_at") or "",
    )[:5]
    if active:
        print("\nleast recently active (top 5):")
        for r in active:
            last = _fmt_ts(r.get("last_activity_at"))
            print(
                f"  {r['name']:40s}  "
                f"activity={r.get('activity_count', 0):3d}  "
                f"use={r.get('use_count', 0):3d}  "
                f"view={r.get('view_count', 0):3d}  "
                f"patches={r.get('patch_count', 0):3d}  "
                f"last_activity={last}"
            )

    # Show top 5 most-active and least-active skills by activity_count
    # (use + view + patch). This is a different signal from
    # least-recently-active: activity_count reflects frequency,
    # last_activity_at reflects recency. A skill touched 30 times a year
    # ago is high-frequency but stale; a skill touched once yesterday is
    # recent but low-frequency. Both can matter.
    active_all = by_state.get("active", [])
    if active_all:
        most_active = sorted(
            active_all,
            key=lambda r: (r.get("activity_count") or 0, r.get("last_activity_at") or ""),
            reverse=True,
        )[:5]
        if most_active and (most_active[0].get("activity_count") or 0) > 0:
            print("\nmost active (top 5):")
            for r in most_active:
                last = _fmt_ts(r.get("last_activity_at"))
                print(
                    f"  {r['name']:40s}  "
                    f"activity={r.get('activity_count', 0):3d}  "
                    f"use={r.get('use_count', 0):3d}  "
                    f"view={r.get('view_count', 0):3d}  "
                    f"patches={r.get('patch_count', 0):3d}  "
                    f"last_activity={last}"
                )

        least_active = sorted(
            active_all,
            key=lambda r: (r.get("activity_count") or 0, r.get("last_activity_at") or ""),
        )[:5]
        if least_active:
            print("\nleast active (top 5):")
            for r in least_active:
                last = _fmt_ts(r.get("last_activity_at"))
                print(
                    f"  {r['name']:40s}  "
                    f"activity={r.get('activity_count', 0):3d}  "
                    f"use={r.get('use_count', 0):3d}  "
                    f"view={r.get('view_count', 0):3d}  "
                    f"patches={r.get('patch_count', 0):3d}  "
                    f"last_activity={last}"
                )

    return 0


def _cmd_run(args) -> int:
    """Generate an approval plan only; never run a mutation or LLM pass."""
    from agent import curator

    if bool(getattr(args, "background", False)):
        print(
            "curator: --background is disabled for deterministic plan generation; "
            "run `hermes curator plan --write` instead",
            file=sys.stderr,
        )
        return 2
    if bool(getattr(args, "consolidate", False)):
        print(
            "curator: --consolidate is disabled; the Curator reviewer has no "
            "mutation authority",
            file=sys.stderr,
        )
        return 2

    if bool(getattr(args, "dry_run", False)):
        print("curator: generating dry-run approval plan (no mutations)...")
    else:
        print("curator: generating approval plan (approval required; no mutations)...")

    try:
        result = curator.run_curator_review(synchronous=True, dry_run=True)
    except Exception as exc:
        print(f"curator: run failed closed: {exc}", file=sys.stderr)
        return 1
    print(f"curator: PLAN.json: {result['plan_path']}")
    return 0


def _cmd_pause(args) -> int:
    from agent import curator
    curator.set_paused(True)
    print("curator: paused")
    return 0


def _cmd_resume(args) -> int:
    from agent import curator
    curator.set_paused(False)
    print("curator: resumed")
    return 0


def _cmd_pin(args) -> int:
    from tools import skill_usage
    if not skill_usage.is_agent_created(args.skill):
        print(
            f"curator: '{args.skill}' is bundled or hub-installed — cannot pin "
            "(only agent-created skills participate in curation)"
        )
        return 1
    skill_usage.set_pinned(args.skill, True)
    print(f"curator: pinned '{args.skill}' (will bypass auto-transitions)")
    return 0


def _cmd_unpin(args) -> int:
    from tools import skill_usage
    if not skill_usage.is_agent_created(args.skill):
        print(
            f"curator: '{args.skill}' is bundled or hub-installed — "
            "there's nothing to unpin (curator only tracks agent-created skills)"
        )
        return 1
    skill_usage.set_pinned(args.skill, False)
    print(f"curator: unpinned '{args.skill}'")
    return 0


def _cmd_list_unmanaged(args) -> int:
    """List curation-eligible skills that carry no provenance marker.

    The same population `status` summarizes, itemized. Useful before deciding
    what to hand over with `adopt`.
    """
    from tools import skill_usage

    rows = skill_usage.unmanaged_report()
    if not rows:
        print("curator: no unmanaged skills — every eligible skill is managed")
        return 0

    print(f"unmanaged skills ({len(rows)}):")
    for r in sorted(rows, key=lambda x: x["name"]):
        why = "created_by:null" if r.get("has_provenance_key") else "no marker"
        last = _fmt_ts(r.get("last_activity_at"))
        print(
            f"  {r['name']:44s} "
            f"activity={r.get('activity_count', 0):4d}  "
            f"last_activity={last:14s}  "
            f"({why})"
        )
    print("\nadopt one with `hermes curator adopt <name>`, "
          "or all with `hermes curator adopt --all-unmanaged`")
    return 0


def _cmd_adopt(args) -> int:
    """Hand unmanaged skills to the curator by explicit user declaration.

    Provenance cannot be inferred from telemetry: a high patch count proves
    the agent MAINTAINS a skill, not that it AUTHORED it (the agent edits
    user-written skills on the user's behalf constantly). So adoption is never
    automatic — the user names what they're handing over, or passes
    ``--all-unmanaged`` to hand over every eligible skill at once.
    """
    from tools import skill_usage

    names = list(getattr(args, "skill", None) or [])
    adopt_all = bool(getattr(args, "all_unmanaged", False))
    if adopt_all:
        if names:
            print("curator: pass either skill names or --all-unmanaged, not both")
            return 1
        names = skill_usage.list_unmanaged_skill_names()
        if not names:
            print("curator: no unmanaged skills to adopt")
            return 0
    if not names:
        print("curator: name a skill to adopt, or pass --all-unmanaged")
        return 1

    dry_run = bool(getattr(args, "dry_run", False))
    if dry_run:
        print(f"curator: would adopt {len(names)} skill(s) (dry run):")
        for n in names:
            print(f"  + {n}")
        return 0

    # Bulk adoption is a real lifecycle change (adopted skills become
    # archivable), so confirm unless the caller opted out.
    if adopt_all and not bool(getattr(args, "yes", False)):
        print(f"curator: adopt {len(names)} unmanaged skill(s) into curator management?")
        print("  they become eligible for automatic staleness + archival")
        try:
            reply = input("  proceed? [y/N] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            reply = ""
        if reply not in {"y", "yes"}:
            print("curator: aborted")
            return 1

    failed = 0
    for n in names:
        ok, msg = skill_usage.adopt_skill(n)
        print(f"curator: {msg}")
        if not ok:
            failed += 1
    if len(names) > 1:
        print(f"curator: adopted {len(names) - failed}/{len(names)}")
    return 1 if failed else 0


def _cmd_restore(args) -> int:
    from tools import skill_usage
    ok, msg = skill_usage.restore_skill(args.skill)
    print(f"curator: {msg}")
    return 0 if ok else 1


def _cmd_audit(args) -> int:
    """Generate a read-only Curator audit without running mutation paths."""
    from agent import curator

    try:
        payload = curator.generate_read_only_audit()
    except Exception as exc:
        print(f"curator: audit failed closed: {exc}", file=sys.stderr)
        return 1
    if args.write:
        output_dir = Path(args.output_dir).expanduser() if args.output_dir else None
        report_dir = curator.write_read_only_audit_report(payload, output_dir=output_dir)
        print(f"curator: read-only audit written to {report_dir}")
        return 0

    if args.format == "json":
        print(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True))
    else:
        print(curator.render_read_only_audit_markdown(payload))
    return 0


def _cmd_plan(args) -> int:
    """Generate a Curator dry-run plan without mutating skills or state."""
    from agent import curator

    try:
        plan = curator.generate_dry_run_plan()
    except Exception as exc:
        print(f"curator: plan failed closed: {exc}", file=sys.stderr)
        return 1
    if args.write:
        output_dir = Path(args.output_dir).expanduser() if args.output_dir else None
        approval_path = curator.write_dry_run_plan(plan, output_dir=output_dir)
        print(f"curator: approval plan written to {approval_path}")
        print("curator: review PLAN.md/PLAN.json, then pass exactly one action id to `hermes curator apply --plan <PLAN.json> --action-id <id>`")
        return 0

    if args.format == "json":
        print(json.dumps(plan, indent=2, ensure_ascii=False, sort_keys=True))
    else:
        counts = plan.get("counts") or {}
        print("curator manual approval plan (dry-run)")
        print(f"  plan id:          {plan.get('plan_id')}")
        print(f"  candidates:       {counts.get('candidates', 0)}")
        print(f"  mutable:          {counts.get('mutable_candidates', 0)}")
        print(f"  proposed actions: {counts.get('proposed_actions', 0)}")
        print(f"  blocked actions:  {counts.get('skipped_blocked_actions', 0)}")
        for action in plan.get("proposed_actions") or []:
            print(f"  - {action.get('action_id')} {action.get('action')}: {action.get('skill')} risk={action.get('risk')} projected={action.get('projected_action')}")
        blocked = plan.get("skipped_blocked_actions") or []
        if blocked:
            print("  blocked:")
            for item in blocked:
                reasons = ", ".join(item.get("blocked_reasons") or [])
                print(f"  - {item.get('action')}: {item.get('name')} blocked={reasons}")
    return 0


def _cmd_apply(args) -> int:
    """Apply explicitly selected actions from a reviewed Curator approval plan."""
    from agent import curator

    plan_path = args.plan or args.approval_file
    if not plan_path:
        print("curator: apply refused: provide --plan <PLAN.json>", file=sys.stderr)
        return 1
    try:
        result = curator.apply_approved_plan(Path(plan_path).expanduser(), approved_action_ids=list(args.action_id or []))
    except Exception as e:
        print(f"curator: apply refused: {e}", file=sys.stderr)
        return 1
    counts = result.get("counts") or {}
    print("curator: apply completed")
    print(
        f"  checked={counts.get('checked', 0)} "
        f"stale={counts.get('marked_stale', 0)} "
        f"archived={counts.get('archived', 0)} "
        f"reactivated={counts.get('reactivated', 0)} "
        f"skipped={counts.get('skipped', 0)}"
    )
    return 0


def _cmd_archive(args) -> int:
    """Refuse the legacy direct archive bypass."""
    print(
        "curator: direct archive is disabled; archive proposals are report-only "
        "and cannot execute in this capability version",
        file=sys.stderr,
    )
    return 2


def _idle_days(record: dict) -> Optional[int]:
    """Days since the skill's last activity (view / use / patch)."""
    ts = record.get("last_activity_at") or record.get("created_at")
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(str(ts))
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return max(0, (datetime.now(timezone.utc) - dt).days)


def _cmd_prune(args) -> int:
    """Refuse the legacy bulk archive bypass."""
    print(
        "curator: direct prune is disabled; use `hermes curator plan` to inspect "
        "deterministic proposals (archive execution remains disabled)",
        file=sys.stderr,
    )
    return 2


def _cmd_backup(args) -> int:
    """Take a manual snapshot of the skills tree. Same mechanism as the
    automatic pre-run snapshot, just user-initiated."""
    from agent import curator_backup
    if not curator_backup.is_enabled():
        print(
            "curator: backups are disabled via config "
            "(`curator.backup.enabled: false`); re-enable to snapshot"
        )
        return 1
    reason = getattr(args, "reason", None) or "manual"
    snap = curator_backup.snapshot_skills(reason=reason)
    if snap is None:
        print("curator: snapshot failed — check logs (backup disabled or IO error)")
        return 1
    print(f"curator: snapshot created at ~/.hermes/skills/.curator_backups/{snap.name}")
    return 0



def _cmd_ledger(args) -> int:
    """List per-mutation audit ledger entries (newest first)."""
    from tools import skill_ledger

    rows = skill_ledger.list_entries(
        skill=getattr(args, "skill", None),
        limit=getattr(args, "limit", None) or 20,
    )
    if not rows:
        print("curator: ledger is empty (or skills.ledger is disabled).")
        return 0
    print(f"{'id':<14} {'when':<12} {'actor':<8} {'action':<12} skill")
    for r in rows:
        evidence = r.get("evidence") or {}
        extra = ""
        if evidence.get("absorbed_into"):
            extra = f"  → absorbed into '{evidence['absorbed_into']}'"
        elif evidence.get("rollback_target"):
            extra = f"  → rollback of {evidence['rollback_target']}"
        print(
            f"{r.get('id', '?'):<14} {_fmt_ts(r.get('ts')):<12} "
            f"{r.get('actor', '?'):<8} {r.get('action', '?'):<12} "
            f"{r.get('skill', '?')}{extra}"
        )
    print(
        "\nRoll back a single mutation with `hermes curator rollback <id>`; "
        "whole-tree snapshots remain available via `hermes curator rollback --list`."
    )
    return 0


def _cmd_purge(args) -> int:
    """Delete archived skills older than curator.archive_ttl_days.

    Explicit command only — never runs automatically. Respects the ledger:
    each purged skill is captured (before-blobs) and recorded as a 'purge'
    entry, so even a purge is auditable and blob-recoverable.
    """
    from hermes_cli.config import cfg_get, load_config
    from tools import skill_ledger
    from tools.skill_usage import _archive_dir

    ttl_days = getattr(args, "days", None)
    if ttl_days is None:
        ttl_days = int(cfg_get(load_config(), "curator", "archive_ttl_days", default=0) or 0)
    if ttl_days <= 0:
        print(
            "curator: purge disabled (curator.archive_ttl_days is 0). Set the "
            "config key or pass --days N to purge archives older than N days."
        )
        return 1

    archive_root = _archive_dir()
    if not archive_root.exists():
        print("curator: no archive directory — nothing to purge.")
        return 0

    import shutil
    import time

    cutoff = time.time() - ttl_days * 86400
    candidates = [
        p for p in archive_root.iterdir()
        if p.is_dir() and p.stat().st_mtime < cutoff
    ]
    if not candidates:
        print(f"curator: no archived skills older than {ttl_days}d.")
        return 0

    print(f"Archived skills older than {ttl_days}d:")
    for p in sorted(candidates):
        print(f"  {p.name}")
    if getattr(args, "dry_run", False):
        print("(dry run — nothing deleted)")
        return 0
    if not getattr(args, "yes", False):
        try:
            ans = input(f"Permanently delete {len(candidates)} archived skill(s)? [y/N] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\ncancelled")
            return 1
        if ans not in {"y", "yes"}:
            print("cancelled")
            return 1

    purged = 0
    for p in sorted(candidates):
        before = skill_ledger.capture_before(
            p, complete_package=True, skill=p.name
        )
        try:
            shutil.rmtree(p)
        except OSError as e:
            print(f"curator: failed to purge {p.name}: {e}")
            continue
        skill_ledger.append_entry(
            "purge",
            p.name,
            before=before or [],
            after=[],
            actor="user",
            evidence={"ttl_days": ttl_days},
        )
        purged += 1
    print(f"curator: purged {purged} archived skill(s). Ledger entries recorded.")
    return 0


def _cmd_rollback(args) -> int:
    """Restore the skills tree from a snapshot. Defaults to newest.

    ``--list`` prints available snapshots and exits. ``--id <stamp>`` picks
    a specific one. Without ``-y``, prompts for confirmation. A safety
    snapshot of the current tree is always taken first, so rollbacks are
    themselves undoable.
    """
    from agent import curator_backup

    if getattr(args, "list", False):
        print(curator_backup.summarize_backups())
        return 0

    backup_id = getattr(args, "backup_id", None)
    target_path = curator_backup._resolve_backup(backup_id)
    if target_path is None:
        rows = curator_backup.list_backups()
        if not rows:
            print(
                "curator: no snapshots exist yet. Take one with "
                "`hermes curator backup` or wait for the next curator run."
            )
        else:
            print(
                f"curator: no snapshot matching "
                f"{'id ' + repr(backup_id) if backup_id else 'your query'}."
            )
            print("Available:")
            print(curator_backup.summarize_backups())
        return 1

    manifest = curator_backup._read_manifest(target_path)
    print(f"Rollback target: {target_path.name}")
    if manifest:
        print(f"  reason:      {manifest.get('reason', '?')}")
        print(f"  created_at:  {manifest.get('created_at', '?')}")
        print(f"  skill files: {manifest.get('skill_files', '?')}")
        cron = manifest.get("cron_jobs") or {}
        if isinstance(cron, dict):
            if cron.get("backed_up"):
                print(
                    f"  cron jobs:   {cron.get('jobs_count', 0)} "
                    f"(will be restored for skill-link fields only)"
                )
            else:
                reason = cron.get("reason", "not captured")
                print(f"  cron jobs:   not in snapshot ({reason})")
    print(
        "\nThis will replace the current ~/.hermes/skills/ tree (a safety "
        "snapshot of the current state is taken first so this is undoable). "
        "Cron jobs that still exist will have their skills/skill fields "
        "restored from the snapshot; all other cron fields are left alone."
    )

    if not getattr(args, "yes", False):
        try:
            ans = input("Proceed? [y/N] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\ncancelled")
            return 1
        if ans not in {"y", "yes"}:
            print("cancelled")
            return 1

    ok, msg, _ = curator_backup.rollback(backup_id=target_path.name)
    if ok:
        print(f"curator: {msg}")
        return 0
    print(f"curator: rollback failed — {msg}")
    return 1


def _cmd_list_archived(args) -> int:
    """List archived (recoverable) skills."""
    from tools import skill_usage
    names = skill_usage.list_archived_skill_names()
    if not names:
        print("curator: no archived skills")
        return 0
    for name in names:
        print(name)
    return 0


def _cmd_usage(args) -> int:
    """Show usage telemetry for ALL skills, with provenance.

    Unlike `status` (curator-scoped to curated candidates), this lists
    every skill on disk — bundled built-ins and hub-installed included — so you
    can see how often each is actually used regardless of curation.
    """
    import json as _json
    from tools import skill_usage

    rows = skill_usage.usage_report()

    prov_filter = getattr(args, "provenance", None)
    if prov_filter:
        rows = [r for r in rows if r.get("provenance") == prov_filter]

    sort_key = getattr(args, "sort", "activity")
    if sort_key == "name":
        rows.sort(key=lambda r: r["name"])
    elif sort_key == "recent":
        # Most-recently-active first; never-active sinks to the bottom.
        rows.sort(key=lambda r: r.get("last_activity_at") or "", reverse=True)
    else:  # "activity" (default): most-used first
        rows.sort(key=lambda r: r.get("activity_count", 0), reverse=True)

    if getattr(args, "json", False):
        print(_json.dumps(rows, indent=2, ensure_ascii=False))
        return 0

    if not rows:
        print("curator: no skills found")
        return 0

    # Provenance tallies for a quick header.
    counts = {"agent": 0, "bundled": 0, "hub": 0}
    for r in rows:
        counts[r.get("provenance", "agent")] = counts.get(r.get("provenance", "agent"), 0) + 1
    print(
        f"skills: {len(rows)} total  "
        f"(agent={counts['agent']}  bundled={counts['bundled']}  hub={counts['hub']})"
    )
    print()
    print(
        f"  {'skill':40s}  {'origin':8s}  "
        f"{'use':>4s}  {'view':>4s}  {'patch':>5s}  {'act':>4s}  last_activity"
    )
    for r in rows:
        last = _fmt_ts(r.get("last_activity_at"))
        print(
            f"  {r['name'][:40]:40s}  "
            f"{r.get('provenance', 'agent'):8s}  "
            f"{r.get('use_count', 0):>4d}  "
            f"{r.get('view_count', 0):>4d}  "
            f"{r.get('patch_count', 0):>5d}  "
            f"{r.get('activity_count', 0):>4d}  "
            f"{last}"
        )
    return 0


def _cmd_inventory(args) -> int:
    """Render the deterministic inventory without importing Curator."""
    from tools.skill_inventory import render_inventory_text, scan_skill_inventory

    try:
        payload = scan_skill_inventory()
        rendered = (
            json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
            if args.format == "json"
            else render_inventory_text(payload) + "\n"
        )
        output = getattr(args, "output", None)
        if output:
            with Path(output).open("x", encoding="utf-8") as handle:
                handle.write(rendered)
            print(f"curator: inventory written to {output}")
        else:
            print(rendered, end="")
    except (OSError, TypeError, ValueError) as exc:
        print(f"curator: inventory failed: {exc}", file=sys.stderr)
        return 1
    return 0


# ---------------------------------------------------------------------------
# argparse wiring (called from hermes_cli.main)
# ---------------------------------------------------------------------------

def register_cli(parent: argparse.ArgumentParser) -> None:
    """Attach `curator` subcommands to *parent*.

    main.py calls this with the ArgumentParser returned by
    ``subparsers.add_parser("curator", ...)``.
    """
    parent.set_defaults(func=lambda a: (parent.print_help(), 0)[1])
    subs = parent.add_subparsers(dest="curator_command")

    p_status = subs.add_parser("status", help="Show curator status and skill stats")
    p_status.set_defaults(func=_cmd_status)

    p_inventory = subs.add_parser(
        "inventory",
        help="Inspect canonical skill identity, provenance, hygiene, and usage aliases (read-only)",
    )
    p_inventory.add_argument(
        "--format", choices=("text", "json"), default="text",
        help="Output format (default: text)",
    )
    p_inventory.add_argument(
        "--json", dest="format", action="store_const", const="json",
        help="Alias for --format json",
    )
    p_inventory.add_argument(
        "--output",
        help="Write the report to a new explicit file; refuses overwrite",
    )
    p_inventory.set_defaults(func=_cmd_inventory)

    p_usage = subs.add_parser(
        "usage",
        help="Show usage telemetry for ALL skills (built-in, hub, agent) with provenance",
    )
    p_usage.add_argument(
        "--sort", choices=("activity", "recent", "name"), default="activity",
        help="Sort order: activity (most-used first, default), recent "
             "(most-recently-active first), or name (alphabetical)",
    )
    p_usage.add_argument(
        "--provenance", choices=("agent", "bundled", "hub"), default=None,
        help="Only show skills of this origin",
    )
    p_usage.add_argument(
        "--json", action="store_true",
        help="Emit the full report as JSON instead of a table",
    )
    p_usage.set_defaults(func=_cmd_usage)

    p_run = subs.add_parser("run", help="Generate and persist an approval plan now")
    p_run.add_argument(
        "--sync", "--synchronous", dest="synchronous", action="store_true",
        help="Compatibility flag; plan generation is always synchronous",
    )
    p_run.add_argument(
        "--background", dest="background", action="store_true",
        help="Disabled; deterministic plan generation is synchronous",
    )
    p_run.add_argument(
        "--dry-run", dest="dry_run", action="store_true",
        help="Compatibility flag; every run is an approval-plan-only dry run",
    )
    p_run.add_argument(
        "--consolidate", dest="consolidate", action="store_true",
        help="Disabled; the dormant reviewer has no mutation authority",
    )
    p_run.set_defaults(func=_cmd_run)

    p_plan = subs.add_parser("plan", aliases=["dry-run"], help="Generate a dry-run manual approval plan")
    p_plan.add_argument(
        "--format", choices=("text", "json"), default="text",
        help="Output format when not writing an approval file (default: text)",
    )
    p_plan.add_argument(
        "--json", dest="format", action="store_const", const="json",
        help="Alias for --format json",
    )
    p_plan.add_argument(
        "--write", action="store_true",
        help="Write PLAN.json and PLAN.md under logs/curator/<plan-id>/",
    )
    p_plan.add_argument(
        "--output-dir",
        help="Optional directory for --write approval plans (default: <HERMES_HOME>/logs/curator)",
    )
    p_plan.set_defaults(func=_cmd_plan)

    p_apply = subs.add_parser("apply", help="Apply explicitly selected actions from a reviewed Curator approval plan")
    p_apply.add_argument("--plan", help="Path to PLAN.json from `hermes curator plan --write`")
    p_apply.add_argument("--approval-file", help="Legacy alias for --plan")
    p_apply.add_argument("--action-id", action="append", default=[], help="Approved action id to apply; repeat for multiple actions. No ids means no-op for Phase 4 plans.")
    p_apply.set_defaults(func=_cmd_apply)

    p_pause = subs.add_parser("pause", help="Pause the curator until resumed")
    p_pause.set_defaults(func=_cmd_pause)

    p_resume = subs.add_parser("resume", help="Resume a paused curator")
    p_resume.set_defaults(func=_cmd_resume)

    p_pin = subs.add_parser("pin", help="Pin a skill so the curator never auto-transitions it")
    p_pin.add_argument("skill", help="Skill name")
    p_pin.set_defaults(func=_cmd_pin)

    p_unpin = subs.add_parser("unpin", help="Unpin a skill")
    p_unpin.add_argument("skill", help="Skill name")
    p_unpin.set_defaults(func=_cmd_unpin)

    subs.add_parser(
        "list-unmanaged",
        help="List curation-eligible skills with no provenance marker",
    ).set_defaults(func=_cmd_list_unmanaged)

    p_adopt = subs.add_parser(
        "adopt",
        help="Hand unmanaged skills to the curator (provenance is a user declaration)",
    )
    p_adopt.add_argument(
        "skill", nargs="*",
        help="Skill name(s) to adopt. Omit when using --all-unmanaged.",
    )
    p_adopt.add_argument(
        "--all-unmanaged", action="store_true",
        help="Adopt every curation-eligible skill that has no provenance marker",
    )
    p_adopt.add_argument(
        "--dry-run", action="store_true",
        help="List what would be adopted without writing anything",
    )
    p_adopt.add_argument(
        "--yes", action="store_true",
        help="Skip the confirmation prompt for --all-unmanaged",
    )
    p_adopt.set_defaults(func=_cmd_adopt)

    p_restore = subs.add_parser("restore", help="Restore an archived skill")
    p_restore.add_argument("skill", help="Skill name")
    p_restore.set_defaults(func=_cmd_restore)

    p_audit = subs.add_parser(
        "audit",
        help="Generate a read-only Curator audit without state or skill mutations",
    )
    p_audit.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format when not writing report files (default: markdown)",
    )
    p_audit.add_argument(
        "--json", dest="format", action="store_const", const="json",
        help="Alias for --format json",
    )
    p_audit.add_argument(
        "--write",
        action="store_true",
        help="Write audit.json and AUDIT.md under logs/curator-audits/",
    )
    p_audit.add_argument(
        "--output-dir",
        help="Optional directory for --write reports (default: <HERMES_HOME>/logs/curator-audits)",
    )
    p_audit.set_defaults(func=_cmd_audit)

    subs.add_parser("list-archived", help="List archived skills")         .set_defaults(func=_cmd_list_archived)

    p_archive = subs.add_parser(
        "archive",
        help="Disabled legacy command; archive proposals are report-only",
    )
    p_archive.add_argument("skill", help="Skill name")
    p_archive.set_defaults(func=_cmd_archive)

    p_prune = subs.add_parser(
        "prune",
        help="Disabled legacy command; use plan/apply for supported actions",
    )
    p_prune.add_argument(
        "--days", type=int, default=90,
        help="Archive skills idle for at least N days (default: 90)",
    )
    p_prune.add_argument(
        "-y", "--yes", action="store_true",
        help="Skip the confirmation prompt",
    )
    p_prune.add_argument(
        "--dry-run", dest="dry_run", action="store_true",
        help="Show what would be archived without doing it",
    )
    p_prune.set_defaults(func=_cmd_prune)

    p_backup = subs.add_parser(
        "backup",
        help="Take a manual tar.gz snapshot of ~/.hermes/skills/",
    )
    p_backup.add_argument(
        "--reason", default=None,
        help="Free-text label stored in manifest.json (default: 'manual')",
    )
    p_backup.set_defaults(func=_cmd_backup)

    p_rollback = subs.add_parser(
        "rollback",
        help="Restore ~/.hermes/skills/ from a curator snapshot "
             "(defaults to the newest)",
    )
    p_rollback.add_argument(
        "--list", action="store_true",
        help="List available snapshots and exit without restoring",
    )
    p_rollback.add_argument(
        "--id", dest="backup_id", default=None,
        help="Snapshot id to restore (see `--list`); default: newest",
    )
    p_rollback.add_argument(
        "-y", "--yes", action="store_true",
        help="Skip confirmation prompt",
    )
    p_rollback.set_defaults(func=_cmd_rollback)


def cli_main(argv=None) -> int:
    """Standalone entry (also usable by hermes_cli.main fallthrough)."""
    parser = argparse.ArgumentParser(prog="hermes curator")
    register_cli(parser)
    args = parser.parse_args(argv)
    fn = getattr(args, "func", None)
    if fn is None:
        parser.print_help()
        return 0
    return int(fn(args) or 0)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(cli_main())
