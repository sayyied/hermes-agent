import json
from datetime import datetime, timezone
from pathlib import Path


def _write_skill(root: Path, rel: str, name: str) -> Path:
    skill_dir = root / "skills" / rel
    skill_dir.mkdir(parents=True, exist_ok=True)
    skill_md = skill_dir / "SKILL.md"
    skill_md.write_text(
        f"---\nname: {name}\ndescription: test skill\n---\n\n# {name}\n",
        encoding="utf-8",
    )
    return skill_md




def _usage_record(created_at: str = "2026-01-01T00:00:00+00:00", *, pinned: bool = False) -> dict:
    return {
        "created_by": "agent",
        "use_count": 0,
        "view_count": 0,
        "patch_count": 0,
        "last_used_at": None,
        "last_viewed_at": None,
        "last_patched_at": None,
        "created_at": created_at,
        "state": "active",
        "pinned": pinned,
        "archived_at": None,
    }


def _snapshot_tree(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not root.exists():
        return out
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        out[rel] = path.read_text(encoding="utf-8", errors="replace")
    return out


def test_generate_read_only_audit_does_not_write_state_usage_or_skills(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text("curator:\n  enabled: false\n", encoding="utf-8")
    _write_skill(tmp_path, "devops/hermes-upgrade-safe", "hermes-upgrade-safe")
    _write_skill(tmp_path, "custom/example-skill", "example-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "hermes-upgrade-safe": _usage_record(),
        "example-skill": _usage_record(),
    }), encoding="utf-8")
    (tmp_path / "skills" / ".bundled_manifest").write_text("bundled-skill:abc123\n", encoding="utf-8")
    (tmp_path / "skills" / ".hub").mkdir()
    (tmp_path / "skills" / ".hub" / "lock.json").write_text(
        json.dumps({"installed": {"hub-skill": {}}}),
        encoding="utf-8",
    )

    before = _snapshot_tree(tmp_path)

    from agent import curator

    payload = curator.generate_read_only_audit(
        now=datetime(2026, 5, 1, tzinfo=timezone.utc)
    )

    after = _snapshot_tree(tmp_path)
    assert after == before
    assert not (tmp_path / "skills" / ".curator_state").exists()
    assert (tmp_path / "skills" / ".usage.json").exists()
    assert not (tmp_path / "skills" / ".archive").exists()
    assert payload["mode"] == "read-only-audit"
    assert payload["config"]["effective_enabled"] is False
    assert payload["mutation_guards"] == {
        "called_apply_automatic_transitions": False,
        "called_run_curator_review": False,
        "called_archive_skill": False,
        "called_skill_manage": False,
        "called_terminal": False,
        "writes_allowed": False,
    }
    protected = {x["name"] for x in payload["protected_unpinned_candidates"]}
    assert "hermes-upgrade-safe" in protected


def test_write_read_only_audit_only_creates_report_files(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text("curator:\n  enabled: false\n", encoding="utf-8")
    _write_skill(tmp_path, "custom/example-skill", "example-skill")

    from agent import curator

    payload = curator.generate_read_only_audit(
        now=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc)
    )
    report_dir = curator.write_read_only_audit_report(payload)

    assert report_dir.parent == tmp_path / "logs" / "curator-audits"
    assert (report_dir / "audit.json").exists()
    assert (report_dir / "AUDIT.md").exists()
    assert json.loads((report_dir / "audit.json").read_text(encoding="utf-8"))["mode"] == "read-only-audit"
    assert "Curator read-only audit" in (report_dir / "AUDIT.md").read_text(encoding="utf-8")
    assert not (tmp_path / "skills" / ".curator_state").exists()
    assert not (tmp_path / "skills" / ".usage.json").exists()
    assert not (tmp_path / "skills" / ".archive").exists()
    assert (tmp_path / "skills" / "custom" / "example-skill" / "SKILL.md").exists()


def test_cli_audit_json_is_read_only(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    _write_skill(tmp_path, "custom/example-skill", "example-skill")

    from hermes_cli.curator import cli_main

    rc = cli_main(["audit", "--format", "json"])
    out = capsys.readouterr().out
    payload = json.loads(out)

    assert rc == 0
    assert payload["mode"] == "read-only-audit"
    assert payload["config"]["source_default_enabled_if_missing"] is False
    assert payload["config"]["default_enabled_risk"] is False
    assert payload["config"]["explicit_enabled_missing"] is True
    assert payload["config"]["effective_enabled"] is False
    assert payload["config"]["apply_limits"] == {
        "require_approval": True,
        "allow_terminal": False,
        "max_actions_per_run": 1,
        "max_archives_per_run": 0,
        "first_run_archive_block": True,
    }
    assert not (tmp_path / "skills" / ".curator_state").exists()
    assert not (tmp_path / "skills" / ".usage.json").exists()
    assert not (tmp_path / "skills" / ".archive").exists()



def test_dry_run_plan_skips_protected_and_writes_no_state(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "devops/hermes-upgrade-safe", "hermes-upgrade-safe")
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(
        json.dumps({
            "hermes-upgrade-safe": {
                "created_by": "agent",
                "use_count": 0,
                "view_count": 0,
                "patch_count": 0,
                "last_used_at": None,
                "last_viewed_at": None,
                "last_patched_at": None,
                "created_at": "2026-01-01T00:00:00+00:00",
                "state": "active",
                "pinned": False,
                "archived_at": None,
            },
            "ordinary-skill": {
                "created_by": "agent",
                "use_count": 0,
                "view_count": 0,
                "patch_count": 0,
                "last_used_at": None,
                "last_viewed_at": None,
                "last_patched_at": None,
                "created_at": "2026-01-01T00:00:00+00:00",
                "state": "active",
                "pinned": False,
                "archived_at": None,
            },
        }),
        encoding="utf-8",
    )
    before = _snapshot_tree(tmp_path)

    from agent import curator

    plan = curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    after = _snapshot_tree(tmp_path)

    assert after == before
    proposed = {(x["name"], x["action"]) for x in plan["proposed_actions"]}
    blocked = {(x["name"], x["action"]) for x in plan["skipped_blocked_actions"]}
    assert ("ordinary-skill", "archive") in proposed
    assert ("hermes-upgrade-safe", "archive") in blocked
    protected = next(x for x in plan["skipped_blocked_actions"] if x["name"] == "hermes-upgrade-safe")
    assert protected["blocked_reasons"]


def test_legacy_approval_file_is_read_only_and_rechecks_approval(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  stale_after_days: 30\n  archive_after_days: 90\n  max_archives_per_run: 1\n  first_run_archive_block: false\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "devops/hermes-upgrade-safe", "hermes-upgrade-safe")
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "hermes-upgrade-safe": _usage_record(),
        "ordinary-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    approval = tmp_path / "approval.json"
    approval.write_text(json.dumps({
        "mode": "curator-approval-file",
        "generated_at": "2026-05-01T00:00:00+00:00",
        "home": str(tmp_path),
        "approved": False,
        "approve_exact_actions": [
            {"name": "ordinary-skill", "action": "archive"},
            {"name": "hermes-upgrade-safe", "action": "archive"},
        ],
    }), encoding="utf-8")

    try:
        curator.apply_approved_plan(approval)
        assert False, "unapproved file should be refused"
    except ValueError as e:
        assert "not approved" in str(e)

    data = json.loads(approval.read_text(encoding="utf-8"))
    data["approved"] = True
    approval.write_text(json.dumps(data), encoding="utf-8")
    try:
        curator.apply_approved_plan(approval)
        assert False, "legacy approval files must not apply mutations"
    except ValueError as e:
        assert "legacy curator approval files are read-only" in str(e)

    assert (tmp_path / "skills" / "custom" / "ordinary-skill" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive" / "ordinary-skill").exists()
    assert (tmp_path / "skills" / "devops" / "hermes-upgrade-safe" / "SKILL.md").exists()



def test_apply_automatic_transitions_requires_approval_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: true\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": {
            "created_by": "agent",
            "use_count": 0,
            "view_count": 0,
            "patch_count": 0,
            "last_used_at": None,
            "last_viewed_at": None,
            "last_patched_at": None,
            "created_at": "2026-01-01T00:00:00+00:00",
            "state": "active",
            "pinned": False,
            "archived_at": None,
        },
    }), encoding="utf-8")

    from agent import curator

    counts = curator.apply_automatic_transitions(now=datetime(2026, 5, 1, tzinfo=timezone.utc))

    assert counts["approval_required"] == 1
    assert counts["archived"] == 0
    assert (tmp_path / "skills" / "custom" / "ordinary-skill" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive").exists()


def test_curator_audit_reports_no_llm_write_tool_surface(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text("curator:\n  enabled: false\n", encoding="utf-8")
    _write_skill(tmp_path, "custom/example-skill", "example-skill")

    from agent import curator

    payload = curator.generate_read_only_audit(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    surface = payload["current_mutating_tool_surface"]
    assert surface["llm_review_prompt_mentions_skill_manage"] is False
    assert surface["llm_review_prompt_mentions_terminal"] is False
    assert surface["run_curator_review_max_iterations"] == 30



def test_empty_allowlist_blocks_approved_apply(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  stale_after_days: 30\n  archive_after_days: 90\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": {
            "created_by": "agent",
            "use_count": 0,
            "view_count": 0,
            "patch_count": 0,
            "last_used_at": None,
            "last_viewed_at": None,
            "last_patched_at": None,
            "created_at": "2026-01-01T00:00:00+00:00",
            "state": "active",
            "pinned": False,
            "archived_at": None,
        },
    }), encoding="utf-8")

    from agent import curator

    plan = curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    assert plan["proposed_actions"] == []
    assert plan["skipped_blocked_actions"][0]["blocked_reasons"] == ["no-allowlist-configured"]

    approval = tmp_path / "PLAN.json"
    action_id = "manual-action-not-in-current-plan"
    approval.write_text(json.dumps({
        "mode": "curator-approval-plan",
        "generated_at": "2026-05-01T00:00:00+00:00",
        "home": str(tmp_path),
        "dry_run": True,
        "approved_action_ids": [],
        "proposed_actions": [{
            "action_id": action_id,
            "name": "ordinary-skill",
            "skill": "ordinary-skill",
            "action": "archive",
            "risk": "high",
            "approved": True,
        }],
    }), encoding="utf-8")
    result = curator.apply_approved_plan(approval, approved_action_ids=[action_id])

    assert result["counts"]["archived"] == 0
    assert result["counts"]["skipped"] == 1
    assert "not in current dry-run plan" in result["details"][0]["reason"]
    assert (tmp_path / "skills" / "custom" / "ordinary-skill" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive").exists()


def test_run_curator_review_writes_approval_file_without_skill_mutation(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: true\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": {
            "created_by": "agent",
            "use_count": 0,
            "view_count": 0,
            "patch_count": 0,
            "last_used_at": None,
            "last_viewed_at": None,
            "last_patched_at": None,
            "created_at": "2026-01-01T00:00:00+00:00",
            "state": "active",
            "pinned": False,
            "archived_at": None,
        },
    }), encoding="utf-8")

    from agent import curator

    result = curator.run_curator_review(synchronous=True)
    approval_path = Path(result["approval_path"])

    assert result["auto_transitions"]["approval_required"] == 1
    assert approval_path.exists()
    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    assert approval["mode"] == "curator-approval-plan"
    assert approval["dry_run"] is True
    assert approval["proposed_actions"][0]["name"] == "ordinary-skill"
    assert approval_path.name == "PLAN.json"
    assert (approval_path.parent / "PLAN.md").exists()
    assert (tmp_path / "skills" / "custom" / "ordinary-skill" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive").exists()



def test_enabled_curator_first_scheduler_tick_seeds_state_without_plan_or_mutation(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: true\n  interval_hours: 168\n  min_idle_hours: 0\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    usage_path = tmp_path / "skills" / ".usage.json"
    usage_path.write_text(json.dumps({"ordinary-skill": _usage_record()}), encoding="utf-8")
    before_usage = usage_path.read_text(encoding="utf-8")

    from agent import curator

    result = curator.maybe_run_curator(idle_for_seconds=999999)

    assert result is None
    state = json.loads((tmp_path / "skills" / ".curator_state").read_text(encoding="utf-8"))
    assert state["last_run_at"]
    assert state["run_count"] == 0
    assert "deferred first run" in state["last_run_summary"]
    assert not (tmp_path / "logs" / "curator").exists()
    assert usage_path.read_text(encoding="utf-8") == before_usage
    assert (tmp_path / "skills" / "custom" / "ordinary-skill" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive").exists()



def test_enabled_curator_due_scheduler_run_writes_plan_only_and_never_applies(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: true\n  interval_hours: 1\n  min_idle_hours: 0\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    usage_path = tmp_path / "skills" / ".usage.json"
    usage_path.write_text(json.dumps({"ordinary-skill": _usage_record()}), encoding="utf-8")
    (tmp_path / "skills" / ".curator_state").write_text(json.dumps({
        "last_run_at": "2026-04-01T00:00:00+00:00",
        "last_run_duration_seconds": None,
        "last_run_summary": None,
        "last_report_path": None,
        "paused": False,
        "run_count": 0,
    }), encoding="utf-8")
    before_usage = usage_path.read_text(encoding="utf-8")

    from agent import curator

    result = curator.maybe_run_curator(idle_for_seconds=999999)

    assert result is not None
    approval_path = Path(result["approval_path"])
    assert approval_path.exists()
    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    assert approval["mode"] == "curator-approval-plan"
    assert approval["dry_run"] is True
    assert approval["counts"]["proposed_actions"] == 1
    assert approval["proposed_actions"][0]["action"] == "archive"
    state = json.loads((tmp_path / "skills" / ".curator_state").read_text(encoding="utf-8"))
    assert state["run_count"] == 1
    assert state["last_approval_path"] == str(approval_path)
    assert "approval required" in state["last_run_summary"]
    assert usage_path.read_text(encoding="utf-8") == before_usage
    assert (tmp_path / "skills" / "custom" / "ordinary-skill" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive").exists()



def test_phase3_policy_blocks_exact_wildcard_path_pinned_and_denylist_precedence(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    protected_path = tmp_path / "skills" / "custom" / "path-protected-skill"
    (tmp_path / "config.yaml").write_text(
        "curator:\n"
        "  enabled: false\n"
        "  stale_after_days: 30\n"
        "  archive_after_days: 90\n"
        "  allowlist:\n"
        "    - ordinary-skill\n"
        "    - honcho-risk\n"
        "    - path-protected-skill\n"
        "    - pinned-skill\n"
        "  denylist:\n"
        "    - honcho-*\n"
        "  protected_paths:\n"
        f"    - {protected_path}\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    _write_skill(tmp_path, "custom/honcho-risk", "honcho-risk")
    _write_skill(tmp_path, "custom/path-protected-skill", "path-protected-skill")
    _write_skill(tmp_path, "custom/pinned-skill", "pinned-skill")
    _write_skill(tmp_path, "devops/hermes-upgrade-safe", "hermes-upgrade-safe")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": _usage_record(),
        "honcho-risk": _usage_record(),
        "path-protected-skill": _usage_record(),
        "pinned-skill": _usage_record(pinned=True),
        "hermes-upgrade-safe": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    plan = curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    mutable = {x["name"] for x in plan["mutable_candidates"]}
    skipped = {x["name"]: x["blocked_reasons"] for x in plan["skipped_blocked_actions"]}
    candidates = {x["name"]: x["blocked_reasons"] for x in plan["candidates"]}

    assert mutable == {"ordinary-skill"}
    assert ("ordinary-skill", "archive") in {(x["name"], x["action"]) for x in plan["proposed_actions"]}
    assert "denylisted" in skipped["honcho-risk"]
    assert any(reason.startswith("protected-prefix:honcho-") for reason in skipped["honcho-risk"])
    assert "protected-path-config" in skipped["path-protected-skill"]
    assert "pinned" in candidates["pinned-skill"]
    assert "protected-name" in skipped["hermes-upgrade-safe"]
    assert "hermes-upgrade-safe" not in mutable


def test_phase3_bundled_and_hub_skills_are_not_mutable_candidates(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  allowlist:\n    - bundled-skill\n    - hub-skill\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/bundled-skill", "bundled-skill")
    _write_skill(tmp_path, "custom/hub-skill", "hub-skill")
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "bundled-skill": _usage_record(),
        "hub-skill": _usage_record(),
        "ordinary-skill": _usage_record(),
    }), encoding="utf-8")
    (tmp_path / "skills" / ".bundled_manifest").write_text("bundled-skill:abc123\n", encoding="utf-8")
    (tmp_path / "skills" / ".hub").mkdir()
    (tmp_path / "skills" / ".hub" / "lock.json").write_text(
        json.dumps({"installed": {"hub-skill": {}}}),
        encoding="utf-8",
    )

    from agent import curator

    plan = curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    candidates = {x["name"] for x in plan["candidates"]}
    mutable = {x["name"] for x in plan["mutable_candidates"]}

    assert candidates == {"ordinary-skill"}
    assert mutable == {"ordinary-skill"}
    assert "bundled-skill" not in candidates
    assert "hub-skill" not in candidates


def test_phase3_llm_candidate_list_excludes_protected_skills(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  allowlist:\n    - ordinary-skill\n    - hermes-upgrade-safe\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    _write_skill(tmp_path, "devops/hermes-upgrade-safe", "hermes-upgrade-safe")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": _usage_record(),
        "hermes-upgrade-safe": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    rendered = curator._render_candidate_list()
    mutable_section = rendered.split("Excluded skills", 1)[0]

    assert "ordinary-skill" in mutable_section
    assert "hermes-upgrade-safe" not in mutable_section
    assert "hermes-upgrade-safe" in rendered
    assert "protected-name" in rendered


def test_phase3_audit_reports_policy_blocked_mutable_candidates(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    protected_path = tmp_path / "skills" / "custom" / "path-protected-skill"
    (tmp_path / "config.yaml").write_text(
        "curator:\n"
        "  enabled: false\n"
        "  allowlist:\n"
        "    - ordinary-skill\n"
        "    - path-protected-skill\n"
        "  protected_paths:\n"
        f"    - {protected_path}\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    _write_skill(tmp_path, "custom/path-protected-skill", "path-protected-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": _usage_record(),
        "path-protected-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    payload = curator.generate_read_only_audit(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    mutable = {x["name"] for x in payload["mutable_candidates"]}
    by_name = {x["name"]: x for x in payload["agent_created_candidates"]}

    assert mutable == {"ordinary-skill"}
    assert payload["counts"]["mutable_candidates"] == 1
    assert "protected-path-config" in by_name["path-protected-skill"]["blocked_reasons"]



def test_phase4_write_approval_plan_creates_plan_json_and_md_without_skill_mutation(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    before_skills = _snapshot_tree(tmp_path / "skills")
    plan = curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    plan_path = curator.write_approval_plan(plan)
    after_skills = _snapshot_tree(tmp_path / "skills")
    saved = json.loads(plan_path.read_text(encoding="utf-8"))

    assert after_skills == before_skills
    assert plan_path == tmp_path / "logs" / "curator" / plan["plan_id"] / "PLAN.json"
    assert (plan_path.parent / "PLAN.md").exists()
    assert saved["mode"] == "curator-approval-plan"
    assert saved["dry_run"] is True
    assert saved["proposed_actions"][0]["action_id"]
    assert saved["proposed_actions"][0]["risk"] == "high"
    assert saved["proposed_actions"][0]["approved"] is False
    assert not (tmp_path / "skills" / ".archive").exists()


def test_phase4_apply_with_no_action_ids_is_noop_for_new_plan(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    result = curator.apply_approved_plan(plan_path, approved_action_ids=[])

    assert result["counts"]["checked"] == 0
    assert result["counts"]["archived"] == 0
    assert result["details"] == []
    assert (tmp_path / "skills" / "custom" / "ordinary-skill" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive").exists()


def test_phase4_archive_requires_action_id_and_per_action_approval(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  stale_after_days: 30\n  archive_after_days: 90\n  max_archives_per_run: 1\n  first_run_archive_block: false\n  allowlist:\n    - ordinary-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    data = json.loads(plan_path.read_text(encoding="utf-8"))
    action_id = data["proposed_actions"][0]["action_id"]

    refused = curator.apply_approved_plan(plan_path, approved_action_ids=[action_id])
    assert refused["counts"]["archived"] == 0
    assert refused["counts"]["skipped"] == 1
    assert "per-action approved=true" in refused["details"][0]["reason"]
    assert (tmp_path / "skills" / "custom" / "ordinary-skill" / "SKILL.md").exists()

    data["proposed_actions"][0]["approved"] = True
    plan_path.write_text(json.dumps(data), encoding="utf-8")
    applied = curator.apply_approved_plan(plan_path, approved_action_ids=[action_id])
    assert applied["counts"]["archived"] == 1
    assert (tmp_path / "skills" / ".archive" / "ordinary-skill").exists()


def test_phase4_manually_edited_plan_cannot_apply_protected_skill(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - ordinary-skill\n    - hermes-upgrade-safe\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/ordinary-skill", "ordinary-skill")
    _write_skill(tmp_path, "devops/hermes-upgrade-safe", "hermes-upgrade-safe")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "ordinary-skill": _usage_record(),
        "hermes-upgrade-safe": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    data = json.loads(plan_path.read_text(encoding="utf-8"))
    action = data["proposed_actions"][0]
    action_id = action["action_id"]
    action["name"] = "hermes-upgrade-safe"
    action["skill"] = "hermes-upgrade-safe"
    action["path"] = str(tmp_path / "skills" / "devops" / "hermes-upgrade-safe")
    action["approved"] = True
    plan_path.write_text(json.dumps(data), encoding="utf-8")

    result = curator.apply_approved_plan(plan_path, approved_action_ids=[action_id])

    assert result["counts"]["archived"] == 0
    assert result["counts"]["skipped"] == 1
    assert "not in current dry-run plan" in result["details"][0]["reason"]
    assert (tmp_path / "skills" / "devops" / "hermes-upgrade-safe" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive" / "hermes-upgrade-safe").exists()



def test_phase5a_apply_refuses_when_require_approval_false(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  require_approval: false\n  stale_after_days: 30\n  archive_after_days: 9999\n  allowlist:\n    - disposable-curator-test-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-curator-test-skill", "disposable-curator-test-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "disposable-curator-test-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    action_id = json.loads(plan_path.read_text(encoding="utf-8"))["proposed_actions"][0]["action_id"]
    try:
        curator.apply_approved_plan(plan_path, approved_action_ids=[action_id])
        assert False, "require_approval=false must refuse apply"
    except ValueError as e:
        assert "require_approval must be true" in str(e)


def test_phase5a_apply_refuses_when_allow_terminal_true(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  require_approval: true\n  allow_terminal: true\n  stale_after_days: 30\n  archive_after_days: 9999\n  allowlist:\n    - disposable-curator-test-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-curator-test-skill", "disposable-curator-test-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "disposable-curator-test-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    action_id = json.loads(plan_path.read_text(encoding="utf-8"))["proposed_actions"][0]["action_id"]
    try:
        curator.apply_approved_plan(plan_path, approved_action_ids=[action_id])
        assert False, "allow_terminal=true must refuse apply"
    except ValueError as e:
        assert "allow_terminal must be false" in str(e)


def test_phase5a_max_actions_per_run_caps_selected_actions(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  require_approval: true\n  allow_terminal: false\n  max_actions_per_run: 1\n  stale_after_days: 30\n  archive_after_days: 9999\n  allowlist:\n    - disposable-one\n    - disposable-two\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-one", "disposable-one")
    _write_skill(tmp_path, "custom/disposable-two", "disposable-two")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "disposable-one": _usage_record(),
        "disposable-two": _usage_record(),
    }), encoding="utf-8")

    from agent import curator
    from tools import skill_usage

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    data = json.loads(plan_path.read_text(encoding="utf-8"))
    ids = [a["action_id"] for a in data["proposed_actions"]]
    result = curator.apply_approved_plan(plan_path, approved_action_ids=ids)

    assert result["counts"]["checked"] == 2
    assert result["counts"]["marked_stale"] == 1
    assert result["counts"]["skipped"] == 1
    assert "max_actions_per_run exceeded" in result["details"][-1]["reason"]
    states = {r["name"]: r["state"] for r in skill_usage.agent_created_report()}
    assert sorted(states.values()).count("stale") == 1


def test_phase5a_archive_blocked_by_zero_archive_cap(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  require_approval: true\n  allow_terminal: false\n  max_actions_per_run: 1\n  max_archives_per_run: 0\n  stale_after_days: 30\n  archive_after_days: 90\n  allowlist:\n    - disposable-curator-test-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-curator-test-skill", "disposable-curator-test-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "disposable-curator-test-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    data = json.loads(plan_path.read_text(encoding="utf-8"))
    data["proposed_actions"][0]["approved"] = True
    plan_path.write_text(json.dumps(data), encoding="utf-8")
    result = curator.apply_approved_plan(plan_path, approved_action_ids=[data["proposed_actions"][0]["action_id"]])

    assert result["counts"]["archived"] == 0
    assert result["counts"]["skipped"] == 1
    assert "archive block" in result["details"][0]["reason"]
    assert (tmp_path / "skills" / "custom" / "disposable-curator-test-skill" / "SKILL.md").exists()
    assert not (tmp_path / "skills" / ".archive").exists()


def test_phase5a_disposable_metadata_action_and_rollback_reactivate(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  require_approval: true\n  allow_terminal: false\n  max_actions_per_run: 1\n  max_archives_per_run: 0\n  stale_after_days: 30\n  archive_after_days: 9999\n  allowlist:\n    - disposable-curator-test-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-curator-test-skill", "disposable-curator-test-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "disposable-curator-test-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator
    from tools import skill_usage

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    action = json.loads(plan_path.read_text(encoding="utf-8"))["proposed_actions"][0]
    assert action["action"] == "mark_stale"
    applied = curator.apply_approved_plan(plan_path, approved_action_ids=[action["action_id"]])
    assert applied["counts"]["marked_stale"] == 1
    assert skill_usage.load_usage()["disposable-curator-test-skill"]["state"] == "stale"
    assert (tmp_path / "skills" / "custom" / "disposable-curator-test-skill" / "SKILL.md").exists()

    usage = skill_usage.load_usage()
    usage["disposable-curator-test-skill"]["last_used_at"] = "2026-05-02T00:00:00+00:00"
    skill_usage.save_usage(usage)
    rollback_plan = curator.generate_dry_run_plan(now=datetime(2026, 5, 2, tzinfo=timezone.utc))
    rollback_action = rollback_plan["proposed_actions"][0]
    assert rollback_action["action"] == "reactivate"
    rollback_path = curator.write_approval_plan(rollback_plan)
    rolled_back = curator.apply_approved_plan(rollback_path, approved_action_ids=[rollback_action["action_id"]])

    assert rolled_back["counts"]["reactivated"] == 1
    assert skill_usage.load_usage()["disposable-curator-test-skill"]["state"] == "active"


def test_phase5c_fail_closed_defaults_and_kill_switch(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.delenv("HERMES_CURATOR_ENABLED", raising=False)
    (tmp_path / "skills").mkdir()

    from agent import curator

    assert curator.is_enabled() is False
    assert curator.should_run_now(now=datetime(2026, 5, 1, tzinfo=timezone.utc)) is False

    (tmp_path / "config.yaml").write_text("curator:\n  enabled: true\n", encoding="utf-8")
    assert curator.is_enabled() is True

    monkeypatch.setenv("HERMES_CURATOR_ENABLED", "0")
    assert curator.is_enabled() is False
    assert curator.generate_read_only_audit(now=datetime(2026, 5, 1, tzinfo=timezone.utc))["config"]["env_kill_switch_active"] is True


def test_phase5c_review_iterations_are_configurable_but_capped(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text("curator:\n  enabled: false\n  max_iterations: 9999\n", encoding="utf-8")

    from agent import curator

    assert curator.get_review_max_iterations() == curator.CURATOR_REVIEW_MAX_ITERATIONS
    audit = curator.generate_read_only_audit(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    assert audit["config"]["review_max_iterations"] == curator.CURATOR_REVIEW_MAX_ITERATIONS
    assert audit["current_mutating_tool_surface"]["run_curator_review_max_iterations"] == curator.CURATOR_REVIEW_MAX_ITERATIONS

    (tmp_path / "config.yaml").write_text("curator:\n  enabled: false\n  max_iterations: 8\n", encoding="utf-8")
    assert curator.get_review_max_iterations() == 8


def test_phase5c_review_prompt_has_no_archive_quota_pressure():
    from agent import curator

    assert "fewer than 10 archives" not in curator.CURATOR_REVIEW_PROMPT
    assert "no archive quota" in curator.CURATOR_REVIEW_PROMPT


def test_phase5d_scheduler_requires_real_idle_measurement(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: true\n  min_idle_hours: 2\n  interval_hours: 0\n",
        encoding="utf-8",
    )

    from agent import curator

    calls = []
    monkeypatch.setattr(curator, "run_curator_review", lambda **kwargs: calls.append(kwargs) or {"ok": True})

    assert curator.maybe_run_curator(idle_for_seconds=None) is None
    assert curator.maybe_run_curator(idle_for_seconds=1.0) is None
    assert calls == []

    assert curator.maybe_run_curator(idle_for_seconds=2 * 3600.0) == {"ok": True}
    assert len(calls) == 1


def test_phase5d_config_defaults_seed_safe_curator_values():
    from hermes_cli.config import DEFAULT_CONFIG

    cur = DEFAULT_CONFIG["curator"]
    assert cur["enabled"] is False
    assert cur["require_approval"] is True
    assert cur["allow_terminal"] is False
    assert cur["max_actions_per_run"] == 1
    assert cur["max_archives_per_run"] == 0
    assert cur["first_run_archive_block"] is True
    assert cur["archive_after_days"] == 9999
    assert cur["allowlist"] == []


def test_phase5e_apply_limits_parse_hand_edited_values_fail_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n"
        "  enabled: false\n"
        "  require_approval: maybe\n"
        "  allow_terminal: 'false'\n"
        "  max_actions_per_run: not-a-number\n"
        "  max_archives_per_run: not-a-number\n"
        "  first_run_archive_block: maybe\n",
        encoding="utf-8",
    )

    from agent import curator

    limits = curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc))["apply_limits"]
    assert limits == {
        "require_approval": True,
        "allow_terminal": False,
        "max_actions_per_run": 1,
        "max_archives_per_run": 0,
        "first_run_archive_block": True,
    }


def test_phase5e_unsafe_auto_apply_is_ignored_even_when_configured(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n"
        "  enabled: true\n"
        "  unsafe_auto_apply: true\n"
        "  stale_after_days: 30\n"
        "  archive_after_days: 9999\n"
        "  allowlist:\n"
        "    - disposable-curator-test-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-curator-test-skill", "disposable-curator-test-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "disposable-curator-test-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator
    from tools import skill_usage

    counts = curator.apply_automatic_transitions(now=datetime(2026, 5, 1, tzinfo=timezone.utc))

    assert counts["approval_required"] == 1
    assert counts["unsafe_auto_apply_ignored"] == 1
    assert counts["marked_stale"] == 0
    assert skill_usage.load_usage()["disposable-curator-test-skill"]["state"] == "active"


def test_phase5e_env_kill_switch_blocks_manual_apply(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setenv("HERMES_CURATOR_ENABLED", "0")
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n"
        "  enabled: false\n"
        "  require_approval: true\n"
        "  allow_terminal: false\n"
        "  stale_after_days: 30\n"
        "  archive_after_days: 9999\n"
        "  allowlist:\n"
        "    - disposable-curator-test-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-curator-test-skill", "disposable-curator-test-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "disposable-curator-test-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator
    from tools import skill_usage

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    action_id = json.loads(plan_path.read_text(encoding="utf-8"))["proposed_actions"][0]["action_id"]
    try:
        curator.apply_approved_plan(plan_path, approved_action_ids=[action_id])
        assert False, "kill switch must block manual apply"
    except ValueError as e:
        assert "kill switch is active" in str(e)

    assert skill_usage.load_usage()["disposable-curator-test-skill"]["state"] == "active"


def test_phase5f_enabled_string_false_is_disabled(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.delenv("HERMES_CURATOR_ENABLED", raising=False)
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text("curator:\n  enabled: 'false'\n", encoding="utf-8")

    from agent import curator

    assert curator.is_enabled() is False
    assert curator.should_run_now(now=datetime(2026, 5, 1, tzinfo=timezone.utc)) is False
    audit = curator.generate_read_only_audit(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    assert audit["config"]["effective_enabled"] is False


def test_phase5f_plan_embedded_approved_action_ids_are_ignored(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n"
        "  enabled: false\n"
        "  require_approval: true\n"
        "  allow_terminal: false\n"
        "  max_actions_per_run: 1\n"
        "  max_archives_per_run: 0\n"
        "  stale_after_days: 30\n"
        "  archive_after_days: 9999\n"
        "  allowlist:\n"
        "    - disposable-curator-test-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-curator-test-skill", "disposable-curator-test-skill")
    (tmp_path / "skills" / ".usage.json").write_text(json.dumps({
        "disposable-curator-test-skill": _usage_record(),
    }), encoding="utf-8")

    from agent import curator
    from tools import skill_usage

    plan_path = curator.write_approval_plan(curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc)))
    data = json.loads(plan_path.read_text(encoding="utf-8"))
    action_id = data["proposed_actions"][0]["action_id"]
    data["approved_action_ids"] = [action_id]
    plan_path.write_text(json.dumps(data), encoding="utf-8")

    result = curator.apply_approved_plan(plan_path)

    assert result["counts"]["checked"] == 0
    assert result["details"] == []
    assert skill_usage.load_usage()["disposable-curator-test-skill"]["state"] == "active"


def test_phase5a_plan_and_audit_expose_limited_apply_guards(tmp_path, monkeypatch):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    (tmp_path / "skills").mkdir()
    (tmp_path / "config.yaml").write_text(
        "curator:\n  enabled: false\n  require_approval: true\n  allow_terminal: false\n  max_actions_per_run: 1\n  max_archives_per_run: 0\n  stale_after_days: 30\n  archive_after_days: 9999\n  allowlist:\n    - disposable-curator-test-skill\n",
        encoding="utf-8",
    )
    _write_skill(tmp_path, "custom/disposable-curator-test-skill", "disposable-curator-test-skill")

    from agent import curator

    plan = curator.generate_dry_run_plan(now=datetime(2026, 5, 1, tzinfo=timezone.utc))
    audit = curator.generate_read_only_audit(now=datetime(2026, 5, 1, tzinfo=timezone.utc))

    assert plan["apply_limits"] == {
        "require_approval": True,
        "allow_terminal": False,
        "max_actions_per_run": 1,
        "max_archives_per_run": 0,
        "first_run_archive_block": True,
    }
    assert audit["config"]["apply_limits"] == plan["apply_limits"]
