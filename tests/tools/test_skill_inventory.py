from __future__ import annotations
import hashlib, json
from pathlib import Path
import pytest
from tools.skill_inventory import canonical_skill_id, project_usage_aliases, render_inventory_text, scan_skill_inventory


def skill(root, rel, name=None, desc="test", body="# Body\n"):
    d = Path(root) / rel; d.mkdir(parents=True, exist_ok=True)
    (d/"SKILL.md").write_text(f"---\nname: {name or d.name}\ndescription: {desc}\n---\n\n{body}", encoding="utf-8")
    return d


def home(tmp_path):
    h=tmp_path/"home"; (h/"skills").mkdir(parents=True); return h


def rows(p): return {r["canonical_id"]:r for r in p["skills"]}


def tree(root):
    out=[]
    for p in sorted(root.rglob("*"), key=lambda x:x.as_posix()):
        if p.is_dir(): out.append((p.relative_to(root).as_posix()+"/","dir"))
        else: out.append((p.relative_to(root).as_posix(),hashlib.sha256(p.read_bytes()).hexdigest()))
    return out


@pytest.mark.parametrize("kind,rel,rid,want",[("local","./devops\\foo",None,"local:devops/foo"),("external","/productivity/getnote","a13f529bd2c4","external:a13f529bd2c4:productivity/getnote"),("plugin","writing-plans","superpowers","plugin:superpowers:writing-plans")])
def test_canonical_ids(kind,rel,rid,want): assert canonical_skill_id(kind,rel,root_id=rid)==want

@pytest.mark.parametrize("rel",["../escape","a/../../escape",""])
def test_canonical_ids_reject_bad_paths(rel):
    with pytest.raises(ValueError): canonical_skill_id("local",rel)


def test_all_provenance_and_stronger_owner(tmp_path):
    h=home(tmp_path); s=h/"skills"
    skill(s,"manual"); skill(s,"devops/agent",name="agent"); skill(s,"bundled"); skill(s,"productivity/getnote",name="Get笔记")
    ext=tmp_path/"external"; skill(ext,"productivity/shared",name="shared")
    (h/"config.yaml").write_text(f"skills:\n  external_dirs:\n    - {ext}\n")
    (s/".bundled_manifest").write_text("bundled:abc\n")
    (s/".hub").mkdir(); (s/".hub/lock.json").write_text(json.dumps({"installed":{"getnote":{"install_path":"productivity/getnote"}}}))
    (s/".usage.json").write_text(json.dumps({"agent":{"created_by":"agent"},"bundled":{"created_by":"agent"},"shared":{"agent_created":True}}))
    p=scan_skill_inventory(h,include_plugins=False); r=rows(p)
    assert r["local:manual"]["provenance"]=="manual"; assert r["local:devops/agent"]["provenance"]=="agent"
    assert r["local:bundled"]["provenance"]=="bundled"; assert r["local:productivity/getnote"]["provenance"]=="hub"
    eid=next(x for x in r if x.startswith("external:")); assert r[eid]["provenance"]=="external"
    assert "ownership_conflict" in r["local:bundled"]["protected_reasons"] and not r["local:bundled"]["curator_managed"]
    assert str(tmp_path) not in json.dumps(p,ensure_ascii=False)


def test_plugin_and_plugin_degradation(tmp_path,monkeypatch):
    h=home(tmp_path); md=skill(tmp_path/"plugin","writing-plans")/"SKILL.md"
    class M: _discovered=True; _plugin_skills={"superpowers:writing-plans":{"path":md,"plugin":"superpowers","bare_name":"writing-plans"}}
    monkeypatch.setattr("tools.skill_inventory._loaded_plugin_manager",lambda:M())
    p=scan_skill_inventory(h); assert rows(p)["plugin:superpowers:writing-plans"]["provenance"]=="plugin"; assert p["source_status"]["plugins"]=="ok"
    monkeypatch.setattr("tools.skill_inventory._loaded_plugin_manager",lambda:None)
    p=scan_skill_inventory(h); assert p["source_status"]["plugins"]=="unavailable"; assert any(i["kind"]=="plugin_source_unavailable" for i in p["issues"])


def test_hygiene_exclusions_duplicates_links_frontmatter(tmp_path):
    h=home(tmp_path); s=h/"skills"; body="# Same\n[bad](references/missing.md)\n"
    one=skill(s,"a/one",name="duplicate",body=body); skill(s,"b/two",name="duplicate",body=body); skill(s,"long",desc="x"*61)
    (one/"references").mkdir(); (one/"references/project-2026-07-15.md").write_text("x"); (one/"references/old").mkdir(); (one/"references/old/SKILL.md").write_text("---\nname: old\n---\n")
    (s/".archive/gone").mkdir(parents=True); (s/".archive/gone/SKILL.md").write_text("---\nname: gone\n---\n")
    (s/"broken").mkdir(); (s/"broken/SKILL.md").write_text("---\nname: [bad\n---\nbody")
    p=scan_skill_inventory(h,include_plugins=False); r=rows(p)
    assert len(p["exact_duplicate_groups"])==1; assert p["summary"]["excluded"]=={"archive_skill_files":1,"inactive_skill_files":0,"support_package_skill_files":1}
    assert r["local:a/one"]["broken_relative_links"]==["references/missing.md"]; assert r["local:a/one"]["support_file_count"]==2; assert r["local:a/one"]["review_signal_support_filenames"]==1
    assert r["local:long"]["prompt_description"]=="x"*57+"..."; assert r["local:long"]["description_truncated"]
    assert r["local:broken"]["malformed_frontmatter"] and "malformed" in r["local:broken"]["protected_reasons"]
    assert any(c["alias"]=="duplicate" for c in p["alias_conflicts"])


def projection_rows(tmp_path):
    root=tmp_path/"skills"
    return [{"canonical_id":"local:devops/foo","display_name":"foo","relative_skill_dir":"devops/foo","root_kind":"local","_trusted_absolute_aliases":[str(root/"devops/foo")]},{"canonical_id":"local:other/foo","display_name":"other-foo","relative_skill_dir":"other/foo","root_kind":"local","_trusted_absolute_aliases":[str(root/"other/foo")] }]


def test_alias_forms_max_timestamps_pin_unknown_fields(tmp_path):
    recs=projection_rows(tmp_path)[:1]; absolute=recs[0]["_trusted_absolute_aliases"][0]
    raw={"foo":{"use_count":2,"view_count":9,"created_at":"2026-02-01T00:00:00Z","pinned":False},"/devops/foo":{"use_count":7,"patch_count":3,"last_used_at":"2026-03-01T00:00:00Z"},"devops:foo":{"use_count":5,"last_used_at":"2026-04-01T00:00:00Z","pinned":True},"devops/foo":{"view_count":4,"created_at":"2026-01-01T00:00:00Z"},absolute:{"patch_count":8,"custom":{"keep":True}},"local:devops/foo":{"use_count":6,"agent_created":True}}
    ps,cs,os=project_usage_aliases(recs,raw); assert not os; x=ps[0]
    assert [x["record"][k] for k in ("use_count","view_count","patch_count","activity_count")]==[7,9,8,24]
    assert x["record"]["last_used_at"]=="2026-04-01T00:00:00Z" and x["record"]["created_at"]=="2026-01-01T00:00:00Z" and x["record"]["pinned"] and x["record"]["agent_created"]
    assert x["unknown_fields"][f"absolute_alias:{hashlib.sha256(absolute.encode()).hexdigest()[:12]}"]["custom"]=={"keep":True}; assert any(c["kind"]=="pinned_conflict" for c in cs)


def test_ambiguous_alias_and_orphan(tmp_path):
    ps,cs,os=project_usage_aliases(projection_rows(tmp_path),{"foo":{"use_count":99},"missing":{"use_count":1}})
    assert all(x["record"]["use_count"]==0 for x in ps); assert any(c["kind"]=="ambiguous_alias" for c in cs); assert os[0]["source_key"]=="missing"


def test_state_pin_and_provenance_conflicts(tmp_path):
    h=home(tmp_path); skill(h/"skills","owned"); (h/"skills/.bundled_manifest").write_text("owned:hash\n")
    (h/"skills/.usage.json").write_text(json.dumps({"owned":{"created_by":"agent","state":"archived","pinned":False},"local:owned":{"state":"active","pinned":True}}))
    p=scan_skill_inventory(h,include_plugins=False); r=rows(p)["local:owned"]
    assert r["provenance"]=="bundled" and r["usage"]["state"]=="active" and r["pinned"]
    assert {"usage_state_conflict","ownership_conflict"}<={i["kind"] for i in p["issues"]}


def test_usage_missing_and_malformed(tmp_path):
    h=home(tmp_path); skill(h/"skills","one"); p=scan_skill_inventory(h,include_plugins=False)
    assert p["source_status"]["usage"]=="absent" and any(a["action"]=="backfill_observability_record" for a in p["migration_plan"]["actions"])
    (h/"skills/.usage.json").write_text("{bad"); p=scan_skill_inventory(h,include_plugins=False)
    assert p["source_status"]["usage"]=="error" and "usage_unknown" in p["skills"][0]["protected_reasons"] and any(i["kind"]=="usage_source_error" and i["blocking"] for i in p["issues"])
    assert p["skills"][0]["provenance"] == "unknown" and not p["skills"][0]["curator_managed"]


def test_cron_absent_valid_legacy_and_corrupt(tmp_path):
    h=home(tmp_path); skill(h/"skills","one"); skill(h/"skills","cat/two")
    assert scan_skill_inventory(h,include_plugins=False)["source_status"]["cron"]=="absent"
    (h/"cron").mkdir(); (h/"cron/jobs.json").write_text(json.dumps({"jobs":[{"enabled":False,"skill":"one"},{"state":"paused","skills":["cat:two"]}]}))
    p=scan_skill_inventory(h,include_plugins=False); assert p["source_status"]["cron"]=="ok" and all(r["cron_referenced"] for r in p["skills"])
    (h/"cron/jobs.json").write_text("bad"); p=scan_skill_inventory(h,include_plugins=False)
    assert p["source_status"]["cron"]=="error" and all("cron_reference_unknown" in r["protected_reasons"] for r in p["skills"]) and any(i["kind"]=="cron_source_error" and i["blocking"] for i in p["issues"])


def test_proposal_actions_stable_and_preserve_unknown_orphan(tmp_path):
    h=home(tmp_path); skill(h/"skills","one"); (h/"skills/.usage.json").write_text(json.dumps({"one":{"use_count":2},"orphan":{"future":7}}))
    a=scan_skill_inventory(h,include_plugins=False); b=scan_skill_inventory(h,include_plugins=False); actions=a["migration_plan"]["actions"]
    assert a["migration_plan"]["mode"]=="proposal_only" and {x["action"] for x in actions}>={"create_canonical_record","preserve_orphan_for_review"}
    req={"action_id","source_keys","target_canonical_id","reason","risk","projected_record"}; assert all(req<=set(x) for x in actions); assert [x["action_id"] for x in actions]==[x["action_id"] for x in b["migration_plan"]["actions"]]
    assert next(x for x in actions if x["action"]=="preserve_orphan_for_review")["projected_record"]["future"]==7


def test_repeated_json_no_write_no_paths_and_text(tmp_path,monkeypatch):
    h=home(tmp_path); skill(h/"skills","cat/one",desc="description"); monkeypatch.setattr("tools.skill_inventory._loaded_plugin_manager",lambda:None)
    before=tree(h); a=json.dumps(scan_skill_inventory(h),sort_keys=True,ensure_ascii=False); middle=tree(h); p=scan_skill_inventory(h); b=json.dumps(p,sort_keys=True,ensure_ascii=False)
    assert a==b and before==middle==tree(h) and str(tmp_path) not in a
    s=p["summary"]; assert s["active_skill_count"]==1 and s["counts_by_provenance"]=={"manual":1} and s["counts_by_category"]=={"cat":1} and s["primary_bytes"]>0 and s["total_source_description_characters"]==11
    assert p["source_status"]["tokenizer"] in {"ok","unavailable"}; text=render_inventory_text(p); assert all(x in text for x in ("verdict:","skills: 1","degraded sources:","migration: proposal-only"))



def test_ownership_names_require_uniqueness_and_conflicts_keep_all_evidence(tmp_path):
    h=home(tmp_path); s=h/"skills"
    skill(s,"a/dup",name="dup"); skill(s,"b/dup",name="dup"); skill(s,"owned",name="owned")
    (s/".bundled_manifest").write_text("dup:hash\nowned:hash\n")
    (s/".hub").mkdir(); (s/".hub/lock.json").write_text(json.dumps({"installed":{"dup":{},"owned":{"install_path":"owned"}}}))
    p=scan_skill_inventory(h,include_plugins=False); r=rows(p)
    assert r["local:a/dup"]["provenance"]=="unknown" and r["local:b/dup"]["provenance"]=="unknown"
    assert any(i["kind"]=="ownership_name_ambiguous" for i in p["issues"])
    assert r["local:owned"]["provenance"]=="hub"
    assert {"hub_lock","bundled_manifest"}<=set(r["local:owned"]["provenance_evidence"])
    assert "ownership_conflict" in r["local:owned"]["protected_reasons"]


def test_malformed_usage_records_and_fields_degrade_and_protect(tmp_path):
    h=home(tmp_path); skill(h/"skills","one")
    (h/"skills/.usage.json").write_text(json.dumps({"one":"bad"}))
    p=scan_skill_inventory(h,include_plugins=False); r=rows(p)["local:one"]
    assert p["source_status"]["usage"]=="degraded" and r["provenance"]=="unknown"
    assert "usage_unknown" in r["protected_reasons"] and not r["curator_managed"]
    assert any(i["kind"]=="malformed_usage_record" for i in p["issues"])
    actions=[a for a in p["migration_plan"]["actions"] if a["target_canonical_id"]=="local:one"]
    assert [a["action"] for a in actions]==["preserve_orphan_for_review"]
    (h/"skills/.usage.json").write_text(json.dumps({"one":{"use_count":"7","last_used_at":"never","pinned":"false"}}))
    p=scan_skill_inventory(h,include_plugins=False)
    assert p["source_status"]["usage"]=="degraded" and any(i["kind"]=="malformed_usage_field" for i in p["issues"])
    (h/"skills/.usage.json").write_text(json.dumps({"one":{"created_by":"agent","state":"CORRUPT"}}))
    p=scan_skill_inventory(h,include_plugins=False); r=rows(p)["local:one"]
    assert p["source_status"]["usage"]=="degraded"
    assert any(i["kind"]=="malformed_usage_field" for i in p["issues"])
    assert "usage_unknown" in r["protected_reasons"] and not r["curator_managed"]


def test_privacy_redacts_embedded_paths_secrets_and_orphan_keys(tmp_path):
    h=home(tmp_path); private="/private/home/alice/token.txt"; windows=r"C:\\Users\\alice\\token.txt"; secret="api_key=super-secret-value"
    skill(h/"skills","one",name="one",desc=f"Read {private} and {windows} with {secret}")
    (h/"skills/.usage.json").write_text(json.dumps({secret:{"note":private}}))
    text=json.dumps(scan_skill_inventory(h,include_plugins=False),sort_keys=True)
    assert private not in text and windows not in text and secret not in text and "super-secret-value" not in text
    assert "absolute-path:" in text and "sensitive_alias:" in text


def test_symlink_directories_are_not_traversed_and_inactive_is_counted(tmp_path):
    h=home(tmp_path); s=h/"skills"; skill(s,"one")
    outside=tmp_path/"outside"; skill(outside,"escape")
    (s/"outside-link").symlink_to(outside,target_is_directory=True)
    (s/"cycle").symlink_to(s,target_is_directory=True)
    skill(s/".inactive","old")
    p=scan_skill_inventory(h,include_plugins=False)
    assert {r["canonical_id"] for r in p["skills"]}=={"local:one"}
    assert p["summary"]["excluded"]["inactive_skill_files"]==1
    assert sum(i["kind"]=="skill_symlink_directory_excluded" for i in p["issues"])==2


def test_corrupt_tokenizer_cache_is_never_loaded_or_rewritten(tmp_path,monkeypatch):
    import tiktoken
    h=home(tmp_path); skill(h/"skills","one")
    cache=tmp_path/"cache"; cache.mkdir(); url="https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken"
    path=cache/hashlib.sha1(url.encode()).hexdigest(); path.write_bytes(b"corrupt")
    monkeypatch.setenv("TIKTOKEN_CACHE_DIR",str(cache))
    monkeypatch.setattr(tiktoken,"get_encoding",lambda *_: (_ for _ in ()).throw(AssertionError("network-capable loader called")))
    before=path.read_bytes(); p=scan_skill_inventory(h,include_plugins=False)
    assert p["source_status"]["tokenizer"]=="unavailable" and path.read_bytes()==before


def test_plugin_partial_failure_is_degraded_not_fatal(tmp_path,monkeypatch):
    h=home(tmp_path); md=skill(tmp_path/"plugin","good")/"SKILL.md"
    class M: _discovered=True; _plugin_skills={"ns:good":{"path":md},"broken":{}}
    monkeypatch.setattr("tools.skill_inventory._loaded_plugin_manager",lambda:M())
    p=scan_skill_inventory(h)
    assert p["source_status"]["plugins"]=="degraded"
    assert "plugin:ns:good" in rows(p) and any(i["kind"]=="plugin_source_error" for i in p["issues"])


def test_agent_skill_with_protection_is_not_curator_managed(tmp_path):
    h=home(tmp_path); skill(h/"skills","one")
    (h/"skills/.usage.json").write_text(json.dumps({"one":{"created_by":"agent","pinned":True}}))
    row=rows(scan_skill_inventory(h,include_plugins=False))["local:one"]
    assert row["provenance"]=="agent" and row["pinned"] and not row["curator_managed"]



def test_fatal_local_root_traversal_error_raises(tmp_path,monkeypatch):
    h=home(tmp_path)
    def unreadable(root,filename,*,followlinks=True,on_error=None):
        error=PermissionError("denied"); error.filename=str(root); on_error(error); return iter(())
    monkeypatch.setattr("tools.skill_inventory.iter_skill_index_files",unreadable)
    with pytest.raises(PermissionError,match="local skills root"):
        scan_skill_inventory(h,include_plugins=False)



@pytest.mark.parametrize("source",["bundled","hub","config"])
def test_malformed_ownership_sources_are_explicit_and_protect(tmp_path,source):
    h=home(tmp_path); skill(h/"skills","one")
    if source=="bundled": (h/"skills/.bundled_manifest").write_text("malformed")
    elif source=="hub":
        (h/"skills/.hub").mkdir(); (h/"skills/.hub/lock.json").write_text("{bad")
    else: (h/"config.yaml").write_text("skills: [bad")
    p=scan_skill_inventory(h,include_plugins=False); row=rows(p)["local:one"]
    status_key="external" if source=="config" else source
    assert p["source_status"][status_key]=="error" and row["provenance"]=="unknown"
    assert "ownership_unknown" in row["protected_reasons"] and any(i["blocking"] for i in p["issues"])



def test_canonical_collision_is_blocking_and_protected(tmp_path,monkeypatch):
    import tools.skill_inventory as module
    h=home(tmp_path); skill(h/"skills","one")
    original=module._scan_root_records
    def duplicate(root,root_kind,*,root_id=None):
        status,records,issues=original(root,root_kind,root_id=root_id)
        if root_kind=="local":
            clone=dict(records[0]); clone["protected_reasons"]=list(records[0]["protected_reasons"]); records.append(clone)
        return status,records,issues
    monkeypatch.setattr(module,"_scan_root_records",duplicate)
    p=scan_skill_inventory(h,include_plugins=False)
    assert any(i["kind"]=="identity_collision" and i["blocking"] for i in p["issues"])
    assert all("identity_collision" in row["protected_reasons"] for row in p["skills"])



def test_tokenizer_path_uses_no_cache_loader():
    import inspect
    import tools.skill_inventory as module
    source=inspect.getsource(module._token_metrics)
    assert "load_tiktoken_bpe" not in source and "get_encoding" not in source



def test_external_root_overlap_is_excluded(tmp_path):
    h=home(tmp_path); skill(h/"skills","one"); (h/"config.yaml").write_text(f"skills:\n  external_dirs:\n    - {h/'skills'}\n")
    p=scan_skill_inventory(h,include_plugins=False)
    assert [row["canonical_id"] for row in p["skills"]]==["local:one"]
    assert p["source_status"]["external"]=="degraded"
    assert any(i["kind"]=="external_source_overlap" for i in p["issues"])


@pytest.mark.parametrize("entry",["malformed",{"install_path":"/one"},{"install_path":r"C:\\skills\\one"}])
def test_malformed_hub_entries_are_untrusted_and_blocking(tmp_path,entry):
    h=home(tmp_path); skill(h/"skills","one"); (h/"skills/.hub").mkdir(); (h/"skills/.hub/lock.json").write_text(json.dumps({"installed":{"one":entry}}))
    p=scan_skill_inventory(h,include_plugins=False); row=rows(p)["local:one"]
    assert p["source_status"]["hub"]=="error" and row["provenance"]=="unknown"
    assert row["curator_managed"] is False and "ownership_unknown" in row["protected_reasons"]
    assert any(i["kind"]=="hub_source_error" and i["blocking"] for i in p["issues"])


def test_malformed_created_by_degrades_and_protects(tmp_path):
    h=home(tmp_path); skill(h/"skills","one"); (h/"skills/.usage.json").write_text(json.dumps({"one":{"created_by":[]}}))
    p=scan_skill_inventory(h,include_plugins=False); row=rows(p)["local:one"]
    assert p["source_status"]["usage"]=="degraded" and row["provenance"]=="unknown"
    assert "usage_unknown" in row["protected_reasons"] and row["curator_managed"] is False
    assert any(i["kind"]=="malformed_usage_field" for i in p["issues"])
    assert any(a["action"]=="preserve_orphan_for_review" for a in p["migration_plan"]["actions"])


def test_nested_evidence_dictionary_keys_are_sanitized(tmp_path):
    h=home(tmp_path); skill(h/"skills","one"); private="/private/home/alice/key"
    (h/"skills/.usage.json").write_text(json.dumps({"orphan":{"custom":{private:"value"}}}))
    text=json.dumps(scan_skill_inventory(h,include_plugins=False),sort_keys=True)
    assert private not in text and "absolute_alias:" in text



def test_overlapping_external_roots_produce_one_physical_record(tmp_path):
    h=home(tmp_path); parent=tmp_path/"external"; child=parent/"nested"; skill(child,"one")
    (h/"config.yaml").write_text(f"skills:\n  external_dirs:\n    - {parent}\n    - {child}\n")
    p=scan_skill_inventory(h,include_plugins=False); external=[r for r in p["skills"] if r["root_kind"]=="external"]
    assert len(external)==1 and p["source_status"]["external"]=="degraded"
    assert any(i["kind"]=="external_source_overlap" for i in p["issues"])
