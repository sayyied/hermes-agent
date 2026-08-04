from __future__ import annotations
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path


def fixture(home: Path):
    d=home/"skills/one"; d.mkdir(parents=True); (d/"SKILL.md").write_text("---\nname: one\ndescription: test\n---\n# Body\n")


def test_registered_default_text():
    import hermes_cli.curator as c
    p=argparse.ArgumentParser(); c.register_cli(p); a=p.parse_args(["inventory"])
    assert a.func is c._cmd_inventory and a.format=="text" and not hasattr(a,"write")


def test_json_stable_parseable_no_curator_or_absolute_path(tmp_path,monkeypatch,capsys):
    import hermes_cli.curator as c
    h=tmp_path/"home"; fixture(h); monkeypatch.setenv("HERMES_HOME",str(h)); monkeypatch.setitem(sys.modules,"agent.curator",None); monkeypatch.setattr("tools.skill_inventory._loaded_plugin_manager",lambda:None)
    monkeypatch.setenv("TIKTOKEN_CACHE_DIR", str(tmp_path / "missing-tokenizer-cache"))
    assert c.cli_main(["inventory","--format","json"])==0; first=capsys.readouterr().out; p=json.loads(first)
    assert p["mode"]=="read_only_inventory" and p["skills"][0]["canonical_id"]=="local:one" and str(tmp_path) not in first
    assert p["source_status"]["tokenizer"] == "unavailable"
    assert c.cli_main(["inventory","--format","json"])==0; assert first==capsys.readouterr().out


def test_text_contract_while_curator_disabled_and_broken(tmp_path,monkeypatch,capsys):
    import hermes_cli.curator as c
    h=tmp_path/"home"; fixture(h); (h/"config.yaml").write_text("curator:\n  enabled: false\n"); monkeypatch.setenv("HERMES_HOME",str(h)); monkeypatch.setattr("tools.skill_inventory._loaded_plugin_manager",lambda:None)
    class Broken:
        def __getattr__(self,n): raise AssertionError(f"curator touched: {n}")
    monkeypatch.setitem(sys.modules,"agent.curator",Broken())
    assert c.cli_main(["inventory","--format","text"])==0; out=capsys.readouterr().out
    assert all(x in out for x in ("verdict:","skills: 1","degraded sources:","migration: proposal-only"))



def test_full_cli_bootstrap_is_byte_and_path_read_only(tmp_path):
    h=tmp_path/"home"; fixture(h)
    def manifest():
        result=[]
        for path in sorted(h.rglob("*"),key=lambda p:p.as_posix()):
            rel=path.relative_to(h).as_posix()
            result.append((rel+"/","dir") if path.is_dir() else (rel,hashlib.sha256(path.read_bytes()).hexdigest()))
        return result
    repo=Path(__file__).resolve().parents[2]
    env=os.environ.copy(); env["HERMES_HOME"]=str(h); env["PYTHONPATH"]=str(repo)
    code="from hermes_cli.main import main; raise SystemExit(main())"
    command=[sys.executable,"-c",code,"curator","inventory","--format","json"]
    before=manifest(); first=subprocess.run(command,cwd=repo,env=env,text=True,capture_output=True,timeout=60)
    middle=manifest(); second=subprocess.run(command,cwd=repo,env=env,text=True,capture_output=True,timeout=60)
    assert first.returncode==second.returncode==0 and not first.stderr and not second.stderr
    assert first.stdout==second.stdout and json.loads(first.stdout)["mode"]=="read_only_inventory"
    assert before==middle==manifest() and not (h/"logs").exists()



def test_missing_local_root_is_fatal(tmp_path,monkeypatch,capsys):
    import hermes_cli.curator as c
    monkeypatch.setenv("HERMES_HOME",str(tmp_path/"missing-home"))
    assert c.cli_main(["inventory","--format","json"])==1
    assert "local skills root is unavailable" in capsys.readouterr().err



def test_full_cli_missing_root_returns_nonzero(tmp_path):
    repo=Path(__file__).resolve().parents[2]; home=tmp_path/"missing-home"
    env=os.environ.copy(); env.update({"HERMES_HOME":str(home),"PYTHONPATH":str(repo)})
    code="from hermes_cli.main import main; raise SystemExit(main())"
    result=subprocess.run([sys.executable,"-c",code,"curator","inventory","--format","json"],cwd=repo,env=env,text=True,capture_output=True,timeout=60)
    assert result.returncode==1 and not result.stdout
    assert "local skills root is unavailable" in result.stderr and not (home/"logs").exists()


def test_json_alias_and_explicit_output_refuse_overwrite(tmp_path, monkeypatch, capsys):
    import hermes_cli.curator as c

    home = tmp_path / "home"
    fixture(home)
    monkeypatch.setenv("HERMES_HOME", str(home))
    output = tmp_path / "inventory.json"
    assert c.cli_main(["inventory", "--json", "--output", str(output)]) == 0
    payload = json.loads(output.read_text())
    assert payload["mode"] == "read_only_inventory"
    capsys.readouterr()
    assert c.cli_main(["inventory", "--json", "--output", str(output)]) == 1
    assert "inventory failed" in capsys.readouterr().err
