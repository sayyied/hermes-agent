"""Fail-closed Curator audit/plan/apply acceptance tests for v0.20."""
from __future__ import annotations
import copy, hashlib, json
from datetime import datetime, timezone
from pathlib import Path
import pytest
NOW=datetime.now(timezone.utc)

def record(state="active", recent=False, pinned=False):
    return {"created_by":"agent","use_count":int(recent),"view_count":0,"patch_count":0,
      "last_used_at":NOW.isoformat() if recent else None,
      "last_viewed_at":None,"last_patched_at":None,"created_at":"2026-01-01T00:00:00+00:00",
      "state":state,"pinned":pinned,"archived_at":None}

def make_home(tmp_path, monkeypatch, names=("ordinary",), archive=9999):
    monkeypatch.setenv("HERMES_HOME",str(tmp_path)); (tmp_path/"skills").mkdir(parents=True,exist_ok=True)
    for name in names:
        f=tmp_path/"skills/custom"/name/"SKILL.md"; f.parent.mkdir(parents=True)
        f.write_text(f"---\nname: {name}\ndescription: test {name}\n---\n# {name}\n")
    (tmp_path/"skills/.usage.json").write_text(json.dumps({n:record() for n in names}))
    allow=", ".join(names)
    (tmp_path/"config.yaml").write_text("curator:\n  enabled: false\n  require_approval: true\n"
      "  allow_terminal: false\n  max_actions_per_run: 1\n  max_archives_per_run: 0\n"
      f"  stale_after_days: 30\n  archive_after_days: {archive}\n  allowlist: [{allow}]\n")
    return tmp_path

def tree(root):
    return {str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in root.rglob("*") if f.is_file()}

def plan_path(home):
    from agent import curator
    plan=curator.generate_dry_run_plan(now=NOW); return plan,curator.write_approval_plan(plan)

def first(plan):
    assert plan["proposed_actions"],json.dumps(plan,indent=2); return plan["proposed_actions"][0]

def test_audit_plan_are_pure_deterministic_private(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch); before=tree(home)
    from agent import curator
    audit=curator.generate_read_only_audit(now=NOW); one=curator.generate_dry_run_plan(now=NOW); two=curator.generate_dry_run_plan(now=NOW)
    assert tree(home)==before and one==two
    assert not audit["mutation_guards"]["writes_allowed"] and not one["writes_allowed"]
    text=json.dumps([audit,one]); assert str(home) not in text
    assert not any(token in text for token in ('"path"','"target"','"relative_path"'))
    assert len(first(one)["action_id"].split(":",1)[1])==64

def test_empty_allowlist_and_hard_protection_block(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch,names=("plan",)); (home/"config.yaml").write_text("curator:\n  stale_after_days: 30\n")
    from agent import curator
    plan=curator.generate_dry_run_plan(now=NOW)
    assert not plan["proposed_actions"] and not plan["mutable_candidates"]
    reasons=plan["skipped_blocked_actions"][0]["blocked_reasons"]
    assert "no-allowlist-configured" in reasons and reasons

def test_archive_is_report_only_even_with_unsafe_config(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch,archive=90)
    cfg=(home/"config.yaml").read_text().replace("max_archives_per_run: 0","max_archives_per_run: 99")
    (home/"config.yaml").write_text(cfg+"  first_run_archive_block: false\n  unsafe_auto_apply: true\n")
    from agent import curator
    plan=curator.generate_dry_run_plan(now=NOW); assert not plan["proposed_actions"]
    action=plan["skipped_blocked_actions"][0]
    assert (action["action"],action["executable"],action["disposition"])==("archive",False,"blocked_capability")
    assert plan["apply_limits"]["max_archives_per_run"]==0 and plan["apply_limits"]["first_run_archive_block"] is True

def test_strict_schema_noop_and_multi_refuse_before_backup(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch,names=("one","two")); plan,path=plan_path(home)
    from agent import curator,curator_backup
    monkeypatch.setattr(curator_backup,"snapshot_skills",lambda *a,**k: pytest.fail("backup called"))
    assert curator.apply_approved_plan(path,[])["counts"]["checked"]==0
    with pytest.raises(ValueError,match="exactly one"):
        curator.apply_approved_plan(path,[a["action_id"] for a in plan["proposed_actions"]])
    bad=copy.deepcopy(plan); bad["proposed_actions"][0]["target"]="/tmp/escape"; path.write_text(json.dumps(bad))
    with pytest.raises(ValueError,match="schema"): curator.apply_approved_plan(path,[first(plan)["action_id"]])

def test_scope_config_content_and_usage_drift_refuse(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch); plan,path=plan_path(home); aid=first(plan)["action_id"]
    from agent import curator
    (home/"skills/custom/ordinary/SKILL.md").write_text("changed")
    with pytest.raises(ValueError,match="stale"): curator.apply_approved_plan(path,[aid])
    other=tmp_path.parent/(tmp_path.name+"-other"); other.mkdir(); make_home(other,monkeypatch)
    with pytest.raises(ValueError,match="scope"): curator.apply_approved_plan(path,[aid])


def test_plan_carries_all_required_fingerprints_and_complete_usage_cas(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    plan, path = plan_path(home)
    required = {
        "source_fingerprint", "policy_fingerprint", "config_fingerprint",
        "home_scope_fingerprint", "lifecycle_fingerprint", "usage_fingerprint",
    }
    assert required <= plan.keys()
    assert all(str(plan[key]).startswith("sha256:") for key in required)
    from agent import curator, curator_backup
    monkeypatch.setattr(curator_backup, "snapshot_skills", lambda *a, **k: pytest.fail("backup called"))
    usage = json.loads((home / "skills/.usage.json").read_text())
    usage["unrelated-concurrent-record"] = record()
    (home / "skills/.usage.json").write_text(json.dumps(usage))
    with pytest.raises(ValueError, match="stale"):
        curator.apply_approved_plan(path, [first(plan)["action_id"]])

def test_apply_marks_one_record_and_verifies_backup(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch,names=("ordinary","unrelated")); plan,path=plan_path(home)
    before=json.loads((home/"skills/.usage.json").read_text()); action=next(a for a in plan["proposed_actions"] if a["name"]=="ordinary")
    from agent import curator
    result=curator.apply_approved_plan(path,[action["action_id"]]); after=json.loads((home/"skills/.usage.json").read_text())
    assert result["counts"]["marked_stale"]==1 and after["ordinary"]["state"]=="stale" and after["unrelated"]==before["unrelated"]
    backup=home/"skills/.curator_backups"/result["details"][0]["backup_id"]
    manifest=json.loads((backup/"manifest.json").read_text()); assert (backup/manifest["archive"]).stat().st_size==manifest["archive_bytes"]

def test_apply_reactivates(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch); (home/"skills/.usage.json").write_text(json.dumps({"ordinary":record("stale",True)}))
    plan,path=plan_path(home); action=first(plan); assert action["action"]=="reactivate"
    from agent import curator
    assert curator.apply_approved_plan(path,[action["action_id"]])["counts"]["reactivated"]==1

def test_partial_failure_rolls_back_exact_bytes(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch); plan,path=plan_path(home); before=(home/"skills/.usage.json").read_bytes()
    from agent import curator,curator_approval
    real=curator_approval._atomic_replace_bytes; calls={"n":0}
    def fault(target,payload,**kwargs):
        calls["n"]+=1; real(target,payload,**kwargs)
        if calls["n"]==1: raise OSError("post replace")
    monkeypatch.setattr(curator_approval,"_atomic_replace_bytes",fault)
    with pytest.raises(RuntimeError,match="rollback completed"): curator.apply_approved_plan(path,[first(plan)["action_id"]])
    assert (home/"skills/.usage.json").read_bytes()==before


def test_corrupted_same_size_backup_refuses_before_usage_mutation(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    plan, path = plan_path(home)
    before = (home / "skills/.usage.json").read_bytes()
    from agent import curator, curator_backup
    real_snapshot = curator_backup.snapshot_skills

    def corrupt(*args, **kwargs):
        snapshot = real_snapshot(*args, **kwargs)
        assert snapshot is not None
        manifest = json.loads((snapshot / "manifest.json").read_text())
        archive = snapshot / manifest["archive"]
        payload = bytearray(archive.read_bytes())
        payload[-1] ^= 1
        archive.write_bytes(payload)
        return snapshot

    monkeypatch.setattr(curator_backup, "snapshot_skills", corrupt)
    with pytest.raises(ValueError, match="digest verification"):
        curator.apply_approved_plan(path, [first(plan)["action_id"]])
    assert (home / "skills/.usage.json").read_bytes() == before


def test_unrelated_usage_change_during_backup_refuses_before_authorized_write(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    plan, path = plan_path(home)
    from agent import curator, curator_backup
    real_snapshot = curator_backup.snapshot_skills

    def concurrent_change(*args, **kwargs):
        snapshot = real_snapshot(*args, **kwargs)
        usage_path = home / "skills/.usage.json"
        usage = json.loads(usage_path.read_text())
        usage["concurrent-unrelated"] = record()
        usage_path.write_text(json.dumps(usage))
        return snapshot

    monkeypatch.setattr(curator_backup, "snapshot_skills", concurrent_change)
    with pytest.raises(ValueError, match="plan changed during backup|complete usage source changed"):
        curator.apply_approved_plan(path, [first(plan)["action_id"]])
    usage = json.loads((home / "skills/.usage.json").read_text())
    assert usage["ordinary"]["state"] == "active"
    assert "concurrent-unrelated" in usage


def test_unrelated_usage_change_at_atomic_boundary_refuses_without_lost_update(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    plan, path = plan_path(home)
    from agent import curator, curator_approval
    real_atomic = curator_approval._atomic_replace_bytes

    def concurrent_boundary(target, payload, **kwargs):
        usage = json.loads(target.read_text())
        usage["concurrent-boundary"] = record()
        target.write_text(json.dumps(usage))
        return real_atomic(target, payload, **kwargs)

    monkeypatch.setattr(curator_approval, "_atomic_replace_bytes", concurrent_boundary)
    with pytest.raises(ValueError, match="mutation boundary"):
        curator.apply_approved_plan(path, [first(plan)["action_id"]])
    usage = json.loads((home / "skills/.usage.json").read_text())
    assert usage["ordinary"]["state"] == "active"
    assert "concurrent-boundary" in usage


def test_write_at_exchange_entry_is_restored_and_refused(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    plan, path = plan_path(home)
    from agent import curator, curator_approval
    real_exchange = curator_approval._exchange_paths
    calls = {"count": 0}

    def concurrent_exchange(first_path, second_path):
        calls["count"] += 1
        if calls["count"] == 1:
            usage = json.loads(second_path.read_text())
            usage["exchange-race"] = record()
            second_path.write_text(json.dumps(usage))
        return real_exchange(first_path, second_path)

    monkeypatch.setattr(curator_approval, "_exchange_paths", concurrent_exchange)
    with pytest.raises(ValueError, match="mutation boundary"):
        curator.apply_approved_plan(path, [first(plan)["action_id"]])
    usage = json.loads((home / "skills/.usage.json").read_text())
    assert usage["ordinary"]["state"] == "active"
    assert "exchange-race" in usage


def test_post_replace_unrelated_change_triggers_target_only_rollback(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    plan, path = plan_path(home)
    from agent import curator, curator_approval
    real_atomic = curator_approval._atomic_replace_bytes
    calls = {"count": 0}

    def concurrent_after_replace(target, payload, **kwargs):
        calls["count"] += 1
        real_atomic(target, payload, **kwargs)
        if calls["count"] == 1:
            usage = json.loads(target.read_text())
            usage["concurrent-after"] = record()
            target.write_text(json.dumps(usage))

    monkeypatch.setattr(curator_approval, "_atomic_replace_bytes", concurrent_after_replace)
    with pytest.raises(RuntimeError, match="without overwriting unrelated changes"):
        curator.apply_approved_plan(path, [first(plan)["action_id"]])
    usage = json.loads((home / "skills/.usage.json").read_text())
    assert usage["ordinary"]["state"] == "active"
    assert "concurrent-after" in usage


def test_backup_symlink_and_config_change_during_backup_refuse(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    plan, path = plan_path(home)
    from agent import curator, curator_backup
    outside = tmp_path / "outside-backups"
    outside.mkdir()
    (home / "skills/.curator_backups").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="backup root"):
        curator.apply_approved_plan(path, [first(plan)["action_id"]])
    assert not list(outside.iterdir())

    (home / "skills/.curator_backups").unlink()
    plan, path = plan_path(home)
    real_snapshot = curator_backup.snapshot_skills

    def change_config(*args, **kwargs):
        snapshot = real_snapshot(*args, **kwargs)
        config_path = home / "config.yaml"
        config_path.write_text(config_path.read_text().replace("allow_terminal: false", "allow_terminal: true"))
        return snapshot

    monkeypatch.setattr(curator_backup, "snapshot_skills", change_config)
    with pytest.raises(ValueError, match="allow_terminal"):
        curator.apply_approved_plan(path, [first(plan)["action_id"]])
    assert json.loads((home / "skills/.usage.json").read_text())["ordinary"]["state"] == "active"

def test_automatic_and_legacy_mutation_paths_fail_closed(tmp_path,monkeypatch,capsys):
    home=make_home(tmp_path,monkeypatch); before=tree(home)
    from agent import curator
    counts=curator.apply_automatic_transitions(now=NOW)
    assert counts["marked_stale"]==counts["archived"]==counts["reactivated"]==0 and tree(home)==before
    assert curator.maybe_run_curator(idle_for_seconds=None) is None
    from hermes_cli.curator import cli_main
    assert cli_main(["archive","ordinary"])!=0 and cli_main(["prune","--yes"])!=0
    assert "disabled" in capsys.readouterr().err

def test_dormant_reviewer_has_no_tools_or_unbounded_loop():
    from agent import curator
    source=Path(curator.__file__).read_text()
    assert "enabled_toolsets=[]" in source and "max_iterations=9999" not in source
    assert "Do not call tools" in curator.CURATOR_REVIEW_PROMPT


def test_cli_json_aliases_are_pure(tmp_path,monkeypatch,capsys):
    home=make_home(tmp_path,monkeypatch); before=tree(home)
    from hermes_cli.curator import cli_main
    assert cli_main(["audit","--json"])==0; assert json.loads(capsys.readouterr().out)["mode"]=="read-only-audit"
    assert cli_main(["plan","--json"])==0; assert json.loads(capsys.readouterr().out)["mode"]=="curator-approval-plan"
    assert tree(home)==before


def test_zero_and_multiple_usage_aliases_fail_closed(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch); from agent import curator
    (home/"skills/.usage.json").write_text("{}")
    zero=curator.generate_dry_run_plan(now=NOW); assert not zero["proposed_actions"]
    (home/"skills/.usage.json").write_text(json.dumps({"ordinary":record(),"local:custom/ordinary":record()}))
    many=curator.generate_dry_run_plan(now=NOW); assert not many["proposed_actions"]
    candidate=next(c for c in many["candidates"] if c["canonical_id"]=="local:custom/ordinary")
    assert any("usage" in reason or "alias" in reason for reason in candidate["blocked_reasons"])


def test_usage_drift_and_symlink_plan_refuse_before_backup(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch); plan,path=plan_path(home); aid=first(plan)["action_id"]
    from agent import curator,curator_backup
    monkeypatch.setattr(curator_backup,"snapshot_skills",lambda *a,**k: pytest.fail("backup called"))
    usage=json.loads((home/"skills/.usage.json").read_text()); usage["ordinary"]["view_count"]=1
    (home/"skills/.usage.json").write_text(json.dumps(usage))
    with pytest.raises(ValueError,match="stale"): curator.apply_approved_plan(path,[aid])
    link=tmp_path/"linked-plan.json"; link.symlink_to(path)
    with pytest.raises(ValueError,match="symlink"): curator.apply_approved_plan(link,[aid])


def test_pinned_prefix_path_cron_and_manual_candidates_protected(tmp_path,monkeypatch):
    names=("pinned","plan","pathskill","cron-skill","manual")
    home=make_home(tmp_path,monkeypatch,names=names)
    usage={name:record(pinned=name=="pinned") for name in names}; usage["manual"].pop("created_by")
    (home/"skills/.usage.json").write_text(json.dumps(usage))
    (home/"cron").mkdir(); (home/"cron/jobs.json").write_text(json.dumps({"jobs":[{"id":"j","skills":["cron-skill"]}]}))
    cfg=(home/"config.yaml").read_text()+"  protected_paths: [custom/pathskill]\n"
    (home/"config.yaml").write_text(cfg)
    from agent import curator
    plan=curator.generate_dry_run_plan(now=NOW)
    assert not plan["proposed_actions"]
    by={c["name"]:c for c in plan["candidates"]}
    for name in names: assert by[name]["blocked_reasons"],name


def test_unknown_top_level_field_rejected(tmp_path,monkeypatch):
    home=make_home(tmp_path,monkeypatch); plan,path=plan_path(home); plan["unexpected"]=True; path.write_text(json.dumps(plan))
    from agent import curator
    with pytest.raises(ValueError,match="schema"): curator.apply_approved_plan(path,[])


def test_elapsed_lifecycle_revalidated_at_apply_time(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch, archive=90)
    from agent import curator, curator_approval, curator_backup
    plan = curator.generate_dry_run_plan(now=datetime(2026, 2, 15, tzinfo=timezone.utc))
    action = first(plan)
    assert action["action"] == "mark_stale"
    path = curator.write_approval_plan(plan)
    real_normalize = curator_approval._normalize_now
    monkeypatch.setattr(
        curator_approval,
        "_normalize_now",
        lambda value: datetime(2026, 5, 1, tzinfo=timezone.utc) if value is None else real_normalize(value),
    )
    monkeypatch.setattr(curator_backup, "snapshot_skills", lambda *a, **k: pytest.fail("backup called"))
    with pytest.raises(ValueError, match="stale"):
        curator.apply_approved_plan(path, [action["action_id"]])
    assert json.loads((home / "skills/.usage.json").read_text())["ordinary"]["state"] == "active"


def test_usage_symlink_refuses_before_backup(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    from agent import curator, curator_backup
    plan, path = plan_path(home)
    action = first(plan)
    usage = home / "skills/.usage.json"
    real_usage = tmp_path.parent / f"{tmp_path.name}-usage.json"
    usage.replace(real_usage)
    usage.symlink_to(real_usage)
    monkeypatch.setattr(curator_backup, "snapshot_skills", lambda *a, **k: pytest.fail("backup called"))
    with pytest.raises(ValueError, match="symlink"):
        curator.apply_approved_plan(path, [action["action_id"]])


def test_plan_parent_symlink_refuses_before_backup(tmp_path, monkeypatch):
    home = make_home(tmp_path, monkeypatch)
    from agent import curator, curator_backup
    plan, path = plan_path(home)
    action = first(plan)
    linked_parent = tmp_path / "linked-plan-parent"
    linked_parent.symlink_to(path.parent, target_is_directory=True)
    monkeypatch.setattr(curator_backup, "snapshot_skills", lambda *a, **k: pytest.fail("backup called"))
    with pytest.raises(ValueError, match="symlink"):
        curator.apply_approved_plan(linked_parent / "PLAN.json", [action["action_id"]])
