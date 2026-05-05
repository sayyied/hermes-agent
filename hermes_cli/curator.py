"""CLI subcommand: `hermes curator <subcommand>`.

Thin shell around agent/curator.py and tools/skill_usage.py. Renders a status
table, triggers a run, pauses/resumes, and pins/unpins skills.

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
    print(f"  last summary:   {summary}")
    _report = state.get("last_report_path")
    if _report:
        print(f"  last report:    {_report}")
    _ih = curator.get_interval_hours()
    _interval_label = (
        f"{_ih // 24}d" if _ih % 24 == 0 and _ih >= 24
        else f"{_ih}h"
    )
    print(f"  interval:       every {_interval_label}")
    print(f"  stale after:    {curator.get_stale_after_days()}d unused")
    print(f"  archive after:  {curator.get_archive_after_days()}d unused")

    rows = skill_usage.agent_created_report()
    if not rows:
        print("\nno agent-created skills")
        return 0

    by_state = {"active": [], "stale": [], "archived": []}
    pinned = []
    for r in rows:
        state_name = r.get("state", "active")
        by_state.setdefault(state_name, []).append(r)
        if r.get("pinned"):
            pinned.append(r["name"])

    print(f"\nagent-created skills: {len(rows)} total")
    for state_name in ("active", "stale", "archived"):
        bucket = by_state.get(state_name, [])
        print(f"  {state_name:10s} {len(bucket)}")

    if pinned:
        print(f"\npinned ({len(pinned)}): {', '.join(pinned)}")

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
    from agent import curator
    if not curator.is_enabled():
        print("curator: disabled via config; enable with `curator.enabled: true`")
        return 1

    print("curator: running review pass...")

    def _on_summary(msg: str) -> None:
        print(msg)

    result = curator.run_curator_review(
        on_summary=_on_summary,
        synchronous=bool(args.synchronous),
    )
    auto = result.get("auto_transitions", {})
    if auto:
        print(
            f"auto: checked={auto.get('checked', 0)} "
            f"stale={auto.get('marked_stale', 0)} "
            f"archived={auto.get('archived', 0)} "
            f"reactivated={auto.get('reactivated', 0)}"
        )
    if not args.synchronous:
        print("llm pass running in background — check `hermes curator status` later")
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


def _cmd_restore(args) -> int:
    from tools import skill_usage
    ok, msg = skill_usage.restore_skill(args.skill)
    print(f"curator: {msg}")
    return 0 if ok else 1


def _cmd_audit(args) -> int:
    """Generate a read-only Curator audit without running mutation paths."""
    from agent import curator

    payload = curator.generate_read_only_audit()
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

    plan = curator.generate_dry_run_plan()
    if args.write:
        output_dir = Path(args.output_dir).expanduser() if args.output_dir else None
        approval_path = curator.write_dry_run_plan(plan, output_dir=output_dir)
        print(f"curator: approval plan written to {approval_path}")
        print("curator: review PLAN.md/PLAN.json, set per-action approved=true for high-risk/archive actions, then run `hermes curator apply --plan <PLAN.json> --action-id <id>`")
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

    p_run = subs.add_parser("run", help="Trigger a curator review now")
    p_run.add_argument(
        "--sync", "--synchronous", dest="synchronous", action="store_true",
        help="Wait for the LLM review pass to finish (default: background thread)",
    )
    p_run.set_defaults(func=_cmd_run)

    p_plan = subs.add_parser("plan", aliases=["dry-run"], help="Generate a dry-run manual approval plan")
    p_plan.add_argument(
        "--format", choices=("text", "json"), default="text",
        help="Output format when not writing an approval file (default: text)",
    )
    p_plan.add_argument(
        "--write", action="store_true",
        help="Write PLAN.json and PLAN.md under logs/curator/<timestamp>/",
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
        "--write",
        action="store_true",
        help="Write audit.json and AUDIT.md under logs/curator-audits/",
    )
    p_audit.add_argument(
        "--output-dir",
        help="Optional directory for --write reports (default: <HERMES_HOME>/logs/curator-audits)",
    )
    p_audit.set_defaults(func=_cmd_audit)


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
