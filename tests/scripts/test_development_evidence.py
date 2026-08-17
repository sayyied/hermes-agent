from __future__ import annotations

import importlib.util
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/development_evidence.py"
SPEC = importlib.util.spec_from_file_location("development_evidence", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def run(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=False)


def git(repo: Path, *args: str) -> str:
    result = run("git", *args, cwd=repo)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "user.name", "Evidence Test")
    (root / "authority.md").write_text(
        "# Capability register\n\nCDO-001\n\n# Acceptance map\n\n"
        "| Acceptance ID | Capability | Required observation |\n"
        "|---|---|---|\n"
        "| CDO-A01 | CDO-001 | one |\n"
        "| CDO-A02 | CDO-001 | two |\n"
        "| CDO-A03 | CDO-001 | three |\n",
        encoding="utf-8",
    )
    (root / "tracked.txt").write_text("one\n", encoding="utf-8")
    git(root, "add", ".")
    git(root, "commit", "-qm", "initial")
    return root


def input_payload(repo: Path, *, receipt_type: str = "capability_checkpoint", actor_kind: str = "sayeeda") -> dict:
    output = repo.parent / "focused-test.log"
    output.write_text("1 passed\n", encoding="utf-8")
    actor = {
        "kind": actor_kind,
        "name": "Sayeeda" if actor_kind == "sayeeda" else "worker",
        "attribution_refs": [],
    }
    return {
        "receipt_type": receipt_type,
        "created_at": "2026-08-16T12:00:00Z",
        "task_id": "cdo-rollout",
        "capability_ids": ["CDO-001"],
        "acceptance_ids": ["CDO-A01"],
        "acceptance_capability_links": [{"acceptance_id": "CDO-A01", "capability_id": "CDO-001"}],
        "actor": actor,
        "delegated_contributors": [],
        "authority_references": {
            "capability_register": {"path": "authority.md"},
            "acceptance_map": {"path": "authority.md"},
        },
        "surfaces": [{"path": "tracked.txt", "mode": "inspected"}],
        "observations": [{
            "acceptance_id": "CDO-A01",
            "disposition": "locally_verified",
            "summary": "Focused behavior observed.",
            "evidence_refs": ["command:test"],
            "evidence_types": ["test"],
            "requires_ui": False,
            "required_ui_evidence": [],
        }],
        "commands": [{
            "id": "test",
            "command": "python -m pytest focused",
            "exit_code": 0,
            "evidence_type": "test",
            "output_path": str(output),
            "started_at": "2026-08-16T11:59:00Z",
            "finished_at": "2026-08-16T12:00:00Z",
        }],
        "artifacts": [],
        "attribution_evidence": [],
        "predecessor_receipts": [],
        "limitations": [],
        "blockers": [],
        "unresolved_risks": [],
        "decision": {"status": "none", "supersedes": []},
        "excluded_claims": ["commit", "push", "pull_request", "merge", "deployment", "release"],
        "observed_states": [],
    }


def capture(repo: Path, payload: dict | None = None) -> dict:
    input_path = repo.parent / "input.json"
    input_path.write_text(json.dumps(payload or input_payload(repo)), encoding="utf-8")
    return MODULE.capture(repo, input_path)


def refresh_id(receipt: dict) -> dict:
    receipt["receipt_id"] = MODULE._receipt_id(receipt)
    return receipt


def valid_evidence_png(width: int = 16, height: int = 16) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    rows = b"".join(b"\x00" + bytes((x + y) % 256 for x in range(width)) for y in range(height))

    def chunk(kind: bytes, content: bytes) -> bytes:
        crc = struct.pack(">I", zlib.crc32(kind + content) & 0xFFFFFFFF)
        return struct.pack(">I", len(content)) + kind + content + crc

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def uniform_color_png(color_type: int, pixel: bytes, width: int = 16, height: int = 16) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    rows = b"".join(b"\x00" + pixel * width for _ in range(height))

    def chunk(kind: bytes, content: bytes) -> bytes:
        crc = struct.pack(">I", zlib.crc32(kind + content) & 0xFFFFFFFF)
        return struct.pack(">I", len(content)) + kind + content + crc

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def validate_semantics(repo: Path, receipt: dict) -> None:
    status = receipt["decision"]["status"].upper()
    decision_text = f"CDO_DECISION: {status}"
    if receipt["decision"]["supersedes"]:
        decision_text += f"\nCDO_SUPERSEDES: {' '.join(receipt['decision']['supersedes'])}"
    with patch.object(MODULE, "_verify_profile_processing", return_value=decision_text):
        MODULE.semantic_validate(receipt, repo / "authority.md", repo / "authority.md")


def named_profile_payload(repo: Path, profile: str, receipt_type: str, status: str) -> dict:
    payload = input_payload(repo, receipt_type=receipt_type, actor_kind="named_profile")
    candidate_id = MODULE.repository_identity(repo, "HEAD")["candidate_id"]
    session_id = f"session-{profile}-1"
    review = repo.parent / f"{profile}-review.txt"
    review.write_text(
        f"profile={profile}\nsession_id={session_id}\ncandidate_id={candidate_id}\ndecision={status}\n",
        encoding="utf-8",
    )
    payload["actor"] = {
        "kind": "named_profile",
        "name": profile.title(),
        "profile": profile,
        "session_id": session_id,
        "attribution_refs": [f"attribution:{profile}-review"],
    }
    payload["attribution_evidence"] = [{
        "id": f"{profile}-review",
        "kind": "profile_session",
        "source": "profile_session_db",
        "profile": profile,
        "session_id": session_id,
        "candidate_id": candidate_id,
        "path": str(review),
    }]
    payload["decision"] = {"status": status, "supersedes": []}
    return payload


def test_clean_and_dirty_candidate_identity_is_deterministic(repo: Path) -> None:
    clean_one = capture(repo)
    clean_two = capture(repo)
    assert clean_one == clean_two
    assert clean_one["repository"]["dirty"]["is_dirty"] is False

    (repo / "tracked.txt").write_text("two\n", encoding="utf-8")
    (repo / "untracked.txt").write_text("new\n", encoding="utf-8")
    dirty_one = capture(repo)
    dirty_two = capture(repo)
    assert dirty_one == dirty_two
    assert dirty_one["receipt_id"] != clean_one["receipt_id"]
    assert dirty_one["repository"]["candidate_id"] != clean_one["repository"]["candidate_id"]
    assert {entry["path"] for entry in dirty_one["repository"]["dirty"]["entries"]} == {"tracked.txt", "untracked.txt"}


def test_dirty_submodule_candidate_is_rejected(repo: Path, tmp_path: Path) -> None:
    child = tmp_path / "child"
    child.mkdir()
    git(child, "init", "-q")
    git(child, "config", "user.email", "test@example.invalid")
    git(child, "config", "user.name", "Evidence Test")
    (child / "payload.txt").write_text("base\n", encoding="utf-8")
    git(child, "add", ".")
    git(child, "commit", "-qm", "base")
    result = run("git", "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(child), "sub", cwd=repo)
    assert result.returncode == 0, result.stderr
    git(repo, "commit", "-qam", "submodule")
    (repo / "sub/payload.txt").write_text("dirty-A\n", encoding="utf-8")
    with pytest.raises(MODULE.EvidenceError, match="dirty submodule candidates are unsupported"):
        MODULE.repository_identity(repo)
    (repo / "sub/payload.txt").write_text("dirty-B\n", encoding="utf-8")
    with pytest.raises(MODULE.EvidenceError, match="dirty submodule candidates are unsupported"):
        MODULE.repository_identity(repo)


def test_modified_deleted_renamed_and_untracked_paths_are_captured(repo: Path) -> None:
    for name in ("modified.txt", "deleted.txt", "rename-me.txt"):
        (repo / name).write_text("base\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "fixtures")
    (repo / "modified.txt").write_text("changed\n", encoding="utf-8")
    (repo / "deleted.txt").unlink()
    git(repo, "mv", "rename-me.txt", "renamed.txt")
    (repo / "untracked.txt").write_text("new\n", encoding="utf-8")

    by_path = {entry["path"]: entry for entry in MODULE.dirty_entries(repo)}
    assert by_path["modified.txt"]["status"].strip() == "M"
    assert by_path["deleted.txt"]["status"].strip() == "D"
    assert by_path["renamed.txt"]["old_path"] == "rename-me.txt"
    assert by_path["untracked.txt"]["status"] == "??"
    assert by_path["deleted.txt"]["worktree"]["kind"] == "absent"
    assert by_path["deleted.txt"]["worktree"]["sha256"] is None


def test_candidate_identity_binds_staged_blob_mode_and_symlink_target(repo: Path) -> None:
    path = repo / "tracked.txt"
    path.write_text("index-a\n", encoding="utf-8")
    git(repo, "add", "tracked.txt")
    path.write_text("same-worktree\n", encoding="utf-8")
    staged_a = MODULE.repository_identity(repo)["candidate_id"]
    path.write_text("index-b\n", encoding="utf-8")
    git(repo, "add", "tracked.txt")
    path.write_text("same-worktree\n", encoding="utf-8")
    staged_b = MODULE.repository_identity(repo)["candidate_id"]
    assert staged_a != staged_b

    path.chmod(0o755)
    mode_a = MODULE.repository_identity(repo)["candidate_id"]
    path.chmod(0o644)
    mode_b = MODULE.repository_identity(repo)["candidate_id"]
    assert mode_a != mode_b

    link = repo / "link"
    link.symlink_to("tracked.txt")
    link_a = MODULE.repository_identity(repo)["candidate_id"]
    link.unlink()
    link.symlink_to("authority.md")
    link_b = MODULE.repository_identity(repo)["candidate_id"]
    assert link_a != link_b


def test_schema_rejects_unsupported_complete_field(repo: Path) -> None:
    receipt = capture(repo)
    receipt["complete"] = True
    with pytest.raises(MODULE.EvidenceError, match="Additional properties"):
        MODULE._schema_validate(receipt)


def test_shipped_receipt_example_is_schema_valid_with_stable_id() -> None:
    path = ROOT / "skills/devops/council-development-orchestration/templates/receipt.schema-valid.example.json"
    receipt = MODULE.load_receipt(path)
    MODULE._schema_validate(receipt)
    MODULE.verify_receipt_id(receipt)


def test_malformed_decision_status_fails_as_controlled_cli_error(repo: Path) -> None:
    receipt = capture(repo)
    receipt["decision"]["status"] = "veto_lift"
    receipt_path = repo.parent / "malformed-receipt.json"
    receipt_path.write_bytes(MODULE.canonical_bytes(receipt))
    result = run(
        sys.executable, str(SCRIPT), "validate", "--repo", str(repo),
        "--receipt", str(receipt_path), "--acceptance-map", str(repo / "authority.md"),
    )
    assert result.returncode == 1
    assert "schema validation failed" in result.stderr
    assert "Traceback" not in result.stderr


def test_unknown_authority_ids_and_missing_evidence_are_rejected(repo: Path) -> None:
    receipt = capture(repo)
    receipt["acceptance_ids"] = ["CDO-A99"]
    receipt["observations"][0]["acceptance_id"] = "CDO-A99"
    refresh_id(receipt)
    with pytest.raises(MODULE.EvidenceError, match="unknown acceptance IDs"):
        validate_semantics(repo, receipt)

    receipt = capture(repo)
    receipt["capability_ids"] = ["NOT-999"]
    with pytest.raises(MODULE.EvidenceError, match="unknown capability IDs"):
        validate_semantics(repo, receipt)

    receipt = capture(repo)
    receipt["observations"][0]["evidence_refs"] = ["command:no-such-proof"]
    with pytest.raises(MODULE.EvidenceError, match="does not resolve"):
        validate_semantics(repo, receipt)


def test_passing_claim_rejects_failed_command_and_tampered_output(repo: Path) -> None:
    payload = input_payload(repo)
    payload["commands"][0]["exit_code"] = 1
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="failed commands"):
        validate_semantics(repo, receipt)

    receipt = capture(repo)
    Path(receipt["commands"][0]["output_path"]).write_text("tampered\n", encoding="utf-8")
    with pytest.raises(MODULE.EvidenceError, match="content digest differs"):
        validate_semantics(repo, receipt)


def test_generic_worker_cannot_issue_verdict(repo: Path) -> None:
    payload = input_payload(repo, receipt_type="domain_review", actor_kind="generic_worker")
    payload["decision"] = {"status": "pass", "supersedes": []}
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="generic workers cannot"):
        validate_semantics(repo, receipt)


def test_named_profile_requires_candidate_bound_attribution(repo: Path) -> None:
    payload = named_profile_payload(repo, "ada", "domain_review", "pass")
    receipt = capture(repo, payload)
    MODULE._schema_validate(receipt)
    validate_semantics(repo, receipt)

    receipt["actor"]["session_id"] = "fabricated"
    with pytest.raises(MODULE.EvidenceError, match="session mismatch"):
        validate_semantics(repo, receipt)


def test_named_profile_decision_must_match_real_processing_output(repo: Path) -> None:
    receipt = capture(repo, named_profile_payload(repo, "ada", "domain_review", "pass"))
    with patch.object(MODULE, "_verify_profile_processing", return_value="profile=ada candidate inspected VETO"):
        with pytest.raises(MODULE.EvidenceError, match="exactly one CDO_DECISION"):
            MODULE.semantic_validate(receipt, repo / "authority.md", repo / "authority.md")

    with patch.object(
        MODULE,
        "_verify_profile_processing",
        return_value="CDO_DECISION: PASS\nCDO_DECISION: VETO",
    ):
        with pytest.raises(MODULE.EvidenceError, match="exactly one CDO_DECISION"):
            MODULE.semantic_validate(receipt, repo / "authority.md", repo / "authority.md")

    with patch.object(MODULE, "_verify_profile_processing", return_value="NOT PASS"):
        with pytest.raises(MODULE.EvidenceError, match="exactly one CDO_DECISION"):
            MODULE.semantic_validate(receipt, repo / "authority.md", repo / "authority.md")


def test_veto_lift_requires_real_same_profile_predecessor(repo: Path) -> None:
    veto = capture(repo, named_profile_payload(repo, "adila", "veto", "veto"))
    veto_path = repo.parent / "veto.json"
    veto_path.write_bytes(MODULE.canonical_bytes(veto))

    payload = named_profile_payload(repo, "adila", "veto_lift", "lift")
    payload["decision"]["supersedes"] = [veto["receipt_id"]]
    payload["predecessor_receipts"] = [{"path": str(veto_path)}]
    lift = capture(repo, payload)
    MODULE._schema_validate(lift)
    MODULE.verify_receipt_id(lift)
    validate_semantics(repo, lift)

    lift["decision"]["supersedes"] = ["dev-evidence-" + "0" * 64]
    with pytest.raises(MODULE.EvidenceError, match="does not resolve"):
        validate_semantics(repo, lift)


def test_receipt_type_and_decision_status_vocabulary_is_consistent(repo: Path) -> None:
    payload = named_profile_payload(repo, "ada", "veto_lift", "veto")
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="requires decision status lift"):
        validate_semantics(repo, receipt)

    payload = named_profile_payload(repo, "ada", "domain_review", "lift")
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="only for veto_lift"):
        validate_semantics(repo, receipt)


def test_ui_acceptance_requires_existing_user_facing_artifact(repo: Path) -> None:
    payload = input_payload(repo)
    payload["observations"][0].update({
        "requires_ui": True,
        "evidence_refs": ["artifact:screen"],
        "evidence_types": ["screenshot"],
        "required_ui_evidence": ["visual"],
    })
    screenshot = repo.parent / "screen.png"
    screenshot.write_bytes(b"not-a-real-png-but-content-addressed")
    payload["artifacts"] = [{
        "id": "screen", "path": str(screenshot), "media_type": "image/png", "evidence_type": "screenshot",
        "candidate_id": MODULE.repository_identity(repo)["candidate_id"],
        "acceptance_ids": ["CDO-A01"], "surface": "example", "state": "success",
        "captured_at": "2026-08-16T12:00:00Z",
    }]
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="invalid media structure"):
        validate_semantics(repo, receipt)

    screenshot.write_bytes(valid_evidence_png())
    receipt = capture(repo, payload)
    validate_semantics(repo, receipt)
    screenshot.unlink()
    with pytest.raises(MODULE.EvidenceError, match="does not exist"):
        validate_semantics(repo, receipt)


def test_ui_interaction_requires_claim_bound_structured_artifact(repo: Path) -> None:
    interaction = repo.parent / "interaction.json"
    candidate_id = MODULE.repository_identity(repo)["candidate_id"]
    interaction.write_text(json.dumps({
        "candidate_id": candidate_id,
        "acceptance_id": "CDO-A01",
        "surface": "example",
        "state": "success",
        "action": "submit",
        "observed_result": {"status": "passed", "expected": "record saved", "actual": "record saved"},
        "captured_at": "2026-08-16T12:00:00Z",
    }), encoding="utf-8")
    payload = input_payload(repo)
    payload["observations"][0].update({
        "requires_ui": True,
        "evidence_refs": ["artifact:interaction"],
        "evidence_types": ["interaction"],
        "required_ui_evidence": ["interaction"],
    })
    payload["artifacts"] = [{
        "id": "interaction", "path": str(interaction), "media_type": "application/json",
        "evidence_type": "interaction", "acceptance_ids": ["CDO-A01"],
        "candidate_id": candidate_id,
        "surface": "example", "state": "success", "captured_at": "2026-08-16T12:00:00Z",
    }]
    receipt = capture(repo, payload)
    validate_semantics(repo, receipt)

    interaction_payload = json.loads(interaction.read_text(encoding="utf-8"))
    interaction_payload["acceptance_id"] = "CDO-A02"
    interaction.write_text(json.dumps(interaction_payload), encoding="utf-8")
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="claim binding differs"):
        validate_semantics(repo, receipt)

    interaction_payload["acceptance_id"] = "CDO-A01"
    interaction_payload["observed_result"] = {"status": "passed", "expected": "", "actual": "saved"}
    interaction.write_text(json.dumps(interaction_payload), encoding="utf-8")
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="empty result field"):
        validate_semantics(repo, receipt)


def test_ui_interaction_command_cannot_replace_structured_artifact(repo: Path) -> None:
    payload = input_payload(repo)
    payload["commands"][0]["evidence_type"] = "interaction"
    payload["observations"][0].update({
        "requires_ui": True,
        "evidence_types": ["interaction"],
        "required_ui_evidence": ["interaction"],
    })
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="lacks an observed interaction artifact"):
        validate_semantics(repo, receipt)


def test_passing_non_ui_observation_rejects_failed_interaction(repo: Path) -> None:
    interaction = repo.parent / "failed-interaction.json"
    candidate_id = MODULE.repository_identity(repo)["candidate_id"]
    interaction.write_text(json.dumps({
        "candidate_id": candidate_id, "acceptance_id": "CDO-A01",
        "surface": "example", "state": "failure", "action": "submit",
        "observed_result": {"status": "failed", "expected": "saved", "actual": "error"},
        "captured_at": "2026-08-16T12:00:00Z",
    }), encoding="utf-8")
    payload = input_payload(repo)
    payload["observations"][0].update({
        "requires_ui": False, "evidence_refs": ["artifact:interaction"],
        "evidence_types": ["interaction"], "required_ui_evidence": [],
    })
    payload["artifacts"] = [{
        "id": "interaction", "path": str(interaction), "media_type": "application/json",
        "evidence_type": "interaction", "acceptance_ids": ["CDO-A01"],
        "candidate_id": candidate_id,
        "surface": "example", "state": "failure", "captured_at": "2026-08-16T12:00:00Z",
    }]
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="passing observation cites failed interactions"):
        validate_semantics(repo, receipt)


def test_png_requires_valid_image_data_not_only_chunk_markers(repo: Path) -> None:
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    def chunk(kind: bytes, content: bytes) -> bytes:
        return struct.pack(">I", len(content)) + kind + content + struct.pack(">I", zlib.crc32(kind + content) & 0xFFFFFFFF)
    marker_only = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IEND", b"")
    assert MODULE._valid_png(marker_only) is False

    indexed_ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 3, 0, 0, 0)
    scanline = zlib.compress(b"\x00\x00")
    no_palette = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", indexed_ihdr) + chunk(b"IDAT", scanline) + chunk(b"IEND", b"")
    assert MODULE._valid_png(no_palette) is False
    bad_palette = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", indexed_ihdr) + chunk(b"PLTE", b"\x00\x00") + chunk(b"IDAT", scanline) + chunk(b"IEND", b"")
    assert MODULE._valid_png(bad_palette) is False
    palette_after_data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", indexed_ihdr) + chunk(b"IDAT", scanline) + chunk(b"PLTE", b"\x00\x00\x00") + chunk(b"IEND", b"")
    assert MODULE._valid_png(palette_after_data) is False
    unknown_critical = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"ABCD", b"") + chunk(b"IDAT", zlib.compress(b"\x00\x00")) + chunk(b"IEND", b"")
    assert MODULE._valid_png(unknown_critical) is False


def test_external_state_requires_resolved_successful_claim_evidence(repo: Path) -> None:
    receipt = capture(repo)
    receipt["excluded_claims"].remove("commit")
    receipt["observed_states"] = [{"claim": "commit", "value": "abc", "evidence_ref": "command:missing"}]
    with pytest.raises(MODULE.EvidenceError, match="does not resolve"):
        validate_semantics(repo, receipt)

    receipt = capture(repo)
    receipt["excluded_claims"].remove("commit")
    receipt["observed_states"] = [{
        "claim": "commit", "value": receipt["repository"]["head_commit"], "evidence_ref": "command:test"
    }]
    receipt["commands"][0]["evidence_type"] = "cli"
    receipt["observations"][0]["evidence_types"] = ["cli"]
    receipt["commands"][0]["exit_code"] = 1
    with pytest.raises(MODULE.EvidenceError, match="failed command"):
        validate_semantics(repo, receipt)


def test_external_state_requires_unique_structured_nonexcluded_claim(repo: Path) -> None:
    receipt = capture(repo)
    receipt["observed_states"] = [{
        "claim": "commit", "value": receipt["repository"]["head_commit"], "evidence_ref": "command:test"
    }]
    receipt["commands"][0]["evidence_type"] = "cli"
    receipt["observations"][0]["evidence_types"] = ["cli"]
    with pytest.raises(MODULE.EvidenceError, match="both observed and excluded"):
        validate_semantics(repo, receipt)

    receipt["excluded_claims"].remove("commit")
    Path(receipt["commands"][0]["output_path"]).write_text("arbitrary successful output", encoding="utf-8")
    receipt["commands"][0]["output_sha256"] = MODULE.sha256_file(Path(receipt["commands"][0]["output_path"]))
    with pytest.raises(MODULE.EvidenceError, match="not structured JSON"):
        validate_semantics(repo, receipt)

    structured = {
        "claim": "commit", "observed": True, "commit_sha": receipt["repository"]["head_commit"],
        "observed_at": "2026-08-16T12:00:00Z",
    }
    output = Path(receipt["commands"][0]["output_path"])
    output.write_text(json.dumps(structured), encoding="utf-8")
    receipt["commands"][0]["output_sha256"] = MODULE.sha256_file(output)
    validate_semantics(repo, receipt)


@pytest.mark.parametrize(
    ("claim", "value", "fields"),
    [
        ("commit", "HEAD", {"commit_sha": "HEAD"}),
        ("push", "a" * 40, {"remote_sha": "a" * 40, "remote": "origin", "branch": "feature"}),
        ("pull_request", "https://example.invalid/pr/1", {"url": "https://example.invalid/pr/1", "number": 1, "state": "open", "head_sha": "b" * 40, "base_branch": "main"}),
        ("merge", "c" * 40, {"commit_sha": "c" * 40, "target_branch": "main", "merged_at": "2026-08-16T12:00:00Z"}),
        ("deployment", "deploy-1", {"deployment_id": "deploy-1", "environment": "staging", "status": "succeeded"}),
        ("release", "v1.0.0", {"tag": "v1.0.0", "release_id": "release-1", "status": "published", "url": "https://example.invalid/releases/v1.0.0"}),
    ],
)
def test_each_external_claim_requires_its_structured_fields(
    repo: Path, claim: str, value: str, fields: dict[str, object]
) -> None:
    receipt = capture(repo)
    head = receipt["repository"]["head_commit"]
    fields = dict(fields)
    fields["observed_at"] = "2026-08-16T12:00:00Z"
    if claim == "commit":
        value = head
        fields["commit_sha"] = head
    elif claim == "push":
        value = head
        fields["remote_sha"] = head
    elif claim == "pull_request":
        fields["head_sha"] = head
    elif claim == "merge":
        value = head
        fields["commit_sha"] = head
    elif claim in {"deployment", "release"}:
        fields["source_commit"] = head
    receipt["excluded_claims"].remove(claim)
    receipt["observed_states"] = [{"claim": claim, "value": value, "evidence_ref": "command:test"}]
    receipt["commands"][0]["evidence_type"] = "cli"
    receipt["observations"][0]["evidence_types"] = ["cli"]
    output = Path(receipt["commands"][0]["output_path"])
    output.write_text(json.dumps({"claim": claim, "observed": True, **fields}), encoding="utf-8")
    receipt["commands"][0]["output_sha256"] = MODULE.sha256_file(output)
    validate_semantics(repo, receipt)

    malformed = {"claim": claim, "observed": True, **fields}
    malformed.pop(next(iter(fields)))
    output.write_text(json.dumps(malformed), encoding="utf-8")
    receipt["commands"][0]["output_sha256"] = MODULE.sha256_file(output)
    with pytest.raises(MODULE.EvidenceError, match="structured field|value mismatch"):
        validate_semantics(repo, receipt)


def test_external_state_rejects_unknown_status_semantics(repo: Path) -> None:
    receipt = capture(repo)
    receipt["excluded_claims"].remove("deployment")
    receipt["observed_states"] = [{"claim": "deployment", "value": "deploy-1", "evidence_ref": "command:test"}]
    receipt["commands"][0]["evidence_type"] = "cli"
    receipt["observations"][0]["evidence_types"] = ["cli"]
    output = Path(receipt["commands"][0]["output_path"])
    output.write_text(json.dumps({
        "claim": "deployment", "observed": True, "deployment_id": "deploy-1",
        "environment": "staging", "status": "anything-goes",
        "source_commit": receipt["repository"]["head_commit"],
        "observed_at": "2026-08-16T12:00:00Z",
    }), encoding="utf-8")
    receipt["commands"][0]["output_sha256"] = MODULE.sha256_file(output)
    with pytest.raises(MODULE.EvidenceError, match="invalid state"):
        validate_semantics(repo, receipt)


def test_canonical_acceptance_capability_relationship_is_enforced(repo: Path) -> None:
    (repo / "authority.md").write_text(
        (repo / "authority.md").read_text(encoding="utf-8") +
        "CDO-002\n| CDO-A04 | CDO-002 | four |\n",
        encoding="utf-8",
    )
    payload = input_payload(repo)
    payload["capability_ids"] = ["CDO-001", "CDO-002"]
    payload["acceptance_capability_links"] = [{"acceptance_id": "CDO-A01", "capability_id": "CDO-002"}]
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="canonical authority"):
        validate_semantics(repo, receipt)


def test_parser_matches_repository_canonical_acceptance_table() -> None:
    plan = ROOT / "docs/plans/2026-08-15-council-development-orchestration-and-evidence-plan.md"
    links = MODULE.acceptance_capability_links_from_map(plan)
    assert links["CDO-A01"] == "CDO-001"
    assert links["CDO-A04"] == "CDO-004"
    assert links["CDO-A12"] == "CDO-010"
    assert MODULE.required_final_decisions_from_map(plan) == {"ada": "pass", "makeda": "lift"}
    policies = MODULE.required_evidence_policies_from_map(plan)
    assert set(policies) == {f"CDO-A{index:02d}" for index in range(1, 13)}
    assert policies["CDO-A11"] == {"command:delegation-current", "command:delegation-baseline"}
    assert any("command:test" not in refs for refs in policies.values())


def test_final_review_requires_authority_pinned_current_profile_decision(repo: Path) -> None:
    authority = repo / "authority.md"
    authority.write_text(
        authority.read_text(encoding="utf-8") + "REQUIRED_FINAL_DECISION: ada=pass\n",
        encoding="utf-8",
    )
    payload = named_profile_payload(repo, "adila", "final_candidate_review", "pass")
    ids = ["CDO-A01", "CDO-A02", "CDO-A03"]
    payload["acceptance_ids"] = ids
    payload["acceptance_capability_links"] = [
        {"acceptance_id": acceptance_id, "capability_id": "CDO-001"} for acceptance_id in ids
    ]
    base = payload["observations"][0]
    payload["observations"] = [
        dict(base, acceptance_id=acceptance_id, disposition="final_candidate_pass") for acceptance_id in ids
    ]
    payload["denominator"] = {
        "acceptance_ids": ids, "unresolved_acceptance_ids": [], "active_veto_receipt_ids": []
    }
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="current-candidate decision is missing: ada=pass"):
        validate_semantics(repo, receipt)


def test_final_review_requires_adila_and_complete_canonical_denominator(repo: Path) -> None:
    payload = named_profile_payload(repo, "ada", "final_candidate_review", "pass")
    payload["acceptance_ids"] = ["CDO-A01", "CDO-A02", "CDO-A03"]
    payload["acceptance_capability_links"] = [
        {"acceptance_id": acceptance_id, "capability_id": "CDO-001"}
        for acceptance_id in payload["acceptance_ids"]
    ]
    payload["denominator"] = {
        "acceptance_ids": payload["acceptance_ids"],
        "unresolved_acceptance_ids": [],
        "active_veto_receipt_ids": [],
    }
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="Adila"):
        validate_semantics(repo, receipt)

    payload = named_profile_payload(repo, "adila", "final_candidate_review", "pass")
    payload["denominator"] = {
        "acceptance_ids": ["CDO-A01"], "unresolved_acceptance_ids": [], "active_veto_receipt_ids": []
    }
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="canonical acceptance map"):
        validate_semantics(repo, receipt)


def test_final_pass_requires_every_row_final_and_no_blocker_contradiction(repo: Path) -> None:
    payload = named_profile_payload(repo, "adila", "final_candidate_review", "pass")
    ids = ["CDO-A01", "CDO-A02", "CDO-A03"]
    payload["acceptance_ids"] = ids
    payload["acceptance_capability_links"] = [
        {"acceptance_id": acceptance_id, "capability_id": "CDO-001"} for acceptance_id in ids
    ]
    base = payload["observations"][0]
    payload["observations"] = [
        dict(base, acceptance_id=acceptance_id, disposition="final_candidate_pass")
        for acceptance_id in ids
    ]
    payload["denominator"] = {
        "acceptance_ids": ids, "unresolved_acceptance_ids": [], "active_veto_receipt_ids": []
    }
    receipt = capture(repo, payload)
    MODULE._schema_validate(receipt)
    validate_semantics(repo, receipt)

    receipt["observations"][1]["disposition"] = "pending"
    with pytest.raises(MODULE.EvidenceError, match="unresolved denominator rows differ"):
        validate_semantics(repo, receipt)

    receipt["observations"][1]["disposition"] = "final_candidate_pass"
    receipt["blockers"] = ["contradictory blocker"]
    with pytest.raises(MODULE.EvidenceError, match="cannot retain blockers"):
        validate_semantics(repo, receipt)


def test_final_registry_rejects_omitted_active_veto(repo: Path) -> None:
    veto_payload = named_profile_payload(repo, "makeda", "veto", "veto")
    veto = capture(repo, veto_payload)
    registry = repo / ".hermes-work" / "evidence" / "CDO-001"
    registry.mkdir(parents=True)
    veto_path = registry / f"{veto['receipt_id']}.json"
    veto_path.write_bytes(MODULE.canonical_bytes(veto))

    payload = named_profile_payload(repo, "adila", "final_candidate_review", "pass")
    ids = ["CDO-A01", "CDO-A02", "CDO-A03"]
    payload["acceptance_ids"] = ids
    payload["acceptance_capability_links"] = [
        {"acceptance_id": acceptance_id, "capability_id": "CDO-001"} for acceptance_id in ids
    ]
    base_observation = payload["observations"][0]
    payload["observations"] = [dict(base_observation, acceptance_id=acceptance_id) for acceptance_id in ids]
    payload["denominator"] = {
        "acceptance_ids": ids, "unresolved_acceptance_ids": [], "active_veto_receipt_ids": []
    }
    final = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="authoritative content-addressed review registry"):
        validate_semantics(repo, final)


def test_final_registry_rejects_deleted_authority_required_veto(repo: Path) -> None:
    marker_id = "dev-evidence-" + "a" * 64
    authority = repo / "authority.md"
    authority.write_text(
        authority.read_text(encoding="utf-8") + f"\nREQUIRED_VETO_RECEIPT: {marker_id}\n",
        encoding="utf-8",
    )
    payload = named_profile_payload(repo, "adila", "final_candidate_review", "veto")
    ids = ["CDO-A01", "CDO-A02", "CDO-A03"]
    payload["acceptance_ids"] = ids
    payload["acceptance_capability_links"] = [
        {"acceptance_id": acceptance_id, "capability_id": "CDO-001"} for acceptance_id in ids
    ]
    base = payload["observations"][0]
    payload["observations"] = [
        dict(base, acceptance_id=acceptance_id, disposition="pending", evidence_refs=[], evidence_types=[])
        for acceptance_id in ids
    ]
    payload["denominator"] = {
        "acceptance_ids": ids, "unresolved_acceptance_ids": ids, "active_veto_receipt_ids": []
    }
    final = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="required veto receipts are missing"):
        validate_semantics(repo, final)


def test_profile_processing_proof_rejects_missing_real_session(repo: Path) -> None:
    record = {
        "id": "missing", "source": "profile_session_db", "profile": "not-a-profile",
        "session_id": "missing", "candidate_id": "candidate-" + "0" * 64,
    }
    with pytest.raises(MODULE.EvidenceError, match="database does not exist"):
        MODULE._verify_profile_processing(repo, record)


def test_overlapping_mutable_paths_fail_and_disjoint_paths_pass() -> None:
    MODULE.validate_path_ownership([
        {"name": "one", "mutable_paths": ["src/one.py"]},
        {"name": "two", "mutable_paths": ["tests/two.py"]},
    ])
    with pytest.raises(MODULE.EvidenceError, match="overlaps"):
        MODULE.validate_path_ownership([
            {"name": "one", "mutable_paths": ["src"]},
            {"name": "two", "mutable_paths": ["src/two.py"]},
        ])
    with pytest.raises(MODULE.EvidenceError, match="duplicate contributor"):
        MODULE.validate_path_ownership([
            {"name": "same", "mutable_paths": ["src/one.py"]},
            {"name": "same", "mutable_paths": ["tests/two.py"]},
        ])


def test_nonfinal_receipt_registry_snapshot_is_not_invalidated_by_later_receipts(repo: Path) -> None:
    receipt = capture(repo)
    receipt["review_registry"]["digest"] = "0" * 64
    refresh_id(receipt)
    validate_semantics(repo, receipt)


def test_b2b_attribution_fails_closed_without_trusted_profile_output_binding(repo: Path) -> None:
    record = {
        "id": "b2b", "source": "b2b_state_db", "profile": "ada",
        "trace_id": "trace-1", "candidate_id": MODULE.repository_identity(repo)["candidate_id"],
    }
    with pytest.raises(MODULE.EvidenceError, match="unsupported without a trusted destination-profile"):
        MODULE._verify_profile_processing(repo, record)


def test_capture_rejects_ui_and_attribution_candidate_rebinding(repo: Path) -> None:
    screenshot = repo.parent / "rebind.png"
    screenshot.write_bytes(valid_evidence_png())
    payload = input_payload(repo)
    payload["artifacts"] = [{
        "id": "screen", "path": str(screenshot), "media_type": "image/png",
        "evidence_type": "screenshot", "candidate_id": "candidate-" + "0" * 64,
        "acceptance_ids": ["CDO-A01"], "surface": "example", "state": "success",
        "captured_at": "2026-08-16T12:00:00Z",
    }]
    with pytest.raises(MODULE.EvidenceError, match="refuses to rebind UI"):
        capture(repo, payload)

    payload = named_profile_payload(repo, "ada", "domain_review", "pass")
    payload["attribution_evidence"][0]["candidate_id"] = "candidate-" + "0" * 64
    with pytest.raises(MODULE.EvidenceError, match="refuses to rebind profile"):
        capture(repo, payload)


def test_ui_evidence_rejects_trivial_pixels_and_stale_capture(repo: Path) -> None:
    assert not MODULE._valid_png(uniform_color_png(2, b"\xff\x00\x00"))
    assert not MODULE._valid_png(uniform_color_png(6, b"\xff\x00\x00\xff"))
    screenshot = repo.parent / "trivial.png"
    screenshot.write_bytes(valid_evidence_png(1, 1))
    candidate_id = MODULE.repository_identity(repo)["candidate_id"]
    payload = input_payload(repo)
    payload["observations"][0].update({
        "requires_ui": True, "evidence_refs": ["artifact:screen"],
        "evidence_types": ["screenshot"], "required_ui_evidence": ["visual"],
    })
    payload["artifacts"] = [{
        "id": "screen", "path": str(screenshot), "media_type": "image/png",
        "evidence_type": "screenshot", "candidate_id": candidate_id,
        "acceptance_ids": ["CDO-A01"], "surface": "example", "state": "success",
        "captured_at": "2026-08-16T12:00:00Z",
    }]
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="invalid media structure"):
        validate_semantics(repo, receipt)

    screenshot.write_bytes(valid_evidence_png())
    payload["artifacts"][0]["captured_at"] = "2000-01-01T00:00:00Z"
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="stale or future-dated"):
        validate_semantics(repo, receipt)


def test_external_state_must_bind_candidate_head_and_fresh_observation(repo: Path) -> None:
    receipt = capture(repo)
    receipt["excluded_claims"].remove("push")
    wrong = "a" * 40 if receipt["repository"]["head_commit"] != "a" * 40 else "b" * 40
    receipt["observed_states"] = [{"claim": "push", "value": wrong, "evidence_ref": "command:test"}]
    receipt["commands"][0]["evidence_type"] = "cli"
    receipt["observations"][0]["evidence_types"] = ["cli"]
    output = Path(receipt["commands"][0]["output_path"])
    output.write_text(json.dumps({
        "claim": "push", "observed": True, "remote_sha": wrong,
        "remote": "origin", "branch": "feature", "observed_at": "2026-08-16T12:00:00Z",
    }), encoding="utf-8")
    receipt["commands"][0]["output_sha256"] = MODULE.sha256_file(output)
    with pytest.raises(MODULE.EvidenceError, match="different candidate head"):
        validate_semantics(repo, receipt)


def test_final_review_rejects_one_generic_command_for_all_policy_rows(repo: Path) -> None:
    authority = repo / "authority.md"
    authority.write_text(authority.read_text(encoding="utf-8") + (
        "REQUIRED_EVIDENCE_POLICY: CDO-A01=command:a01\n"
        "REQUIRED_EVIDENCE_POLICY: CDO-A02=command:a02\n"
        "REQUIRED_EVIDENCE_POLICY: CDO-A03=command:a03\n"
    ), encoding="utf-8")
    payload = named_profile_payload(repo, "adila", "final_candidate_review", "pass")
    ids = ["CDO-A01", "CDO-A02", "CDO-A03"]
    payload["acceptance_ids"] = ids
    payload["acceptance_capability_links"] = [
        {"acceptance_id": acceptance_id, "capability_id": "CDO-001"} for acceptance_id in ids
    ]
    base = payload["observations"][0]
    payload["observations"] = [
        dict(base, acceptance_id=acceptance_id, disposition="final_candidate_pass") for acceptance_id in ids
    ]
    payload["denominator"] = {
        "acceptance_ids": ids, "unresolved_acceptance_ids": [], "active_veto_receipt_ids": []
    }
    receipt = capture(repo, payload)
    with pytest.raises(MODULE.EvidenceError, match="acceptance-specific evidence"):
        validate_semantics(repo, receipt)


def test_stale_head_and_validate_path_are_rejected(repo: Path) -> None:
    receipt = capture(repo)
    receipt_path = repo.parent / "receipt.json"
    receipt_path.write_bytes(MODULE.canonical_bytes(receipt))
    (repo / "later.txt").write_text("later\n", encoding="utf-8")
    git(repo, "add", "later.txt")
    git(repo, "commit", "-qm", "later")
    with pytest.raises(MODULE.EvidenceError, match="differs from receipt"):
        MODULE.verify_current(repo, receipt)
    result = run(
        sys.executable, str(SCRIPT), "validate", "--repo", str(repo),
        "--receipt", str(receipt_path), "--acceptance-map", str(repo / "authority.md"),
    )
    assert result.returncode == 1
    assert "differs from receipt" in result.stderr


def test_validate_cli_is_read_only(repo: Path) -> None:
    receipt = capture(repo)
    receipt_path = repo.parent / "receipt.json"
    receipt_path.write_bytes(MODULE.canonical_bytes(receipt))
    before = git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    result = run(
        sys.executable, str(SCRIPT), "validate", "--repo", str(repo),
        "--receipt", str(receipt_path), "--acceptance-map", str(repo / "authority.md"),
    )
    after = git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["status"] == "valid"
    assert before == after


def test_default_output_is_outside_tracked_source(repo: Path) -> None:
    receipt = capture(repo)
    output = MODULE.default_output(repo, receipt)
    assert output.is_relative_to(repo / ".hermes-work" / "evidence")
