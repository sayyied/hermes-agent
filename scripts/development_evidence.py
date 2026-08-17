#!/usr/bin/env python3
"""Capture and validate candidate-bound development evidence receipts.

The CLI never executes commands contained in a receipt. Capture observes Git and
content identities; validate and verify-current are read-only.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sqlite3
import stat
import struct
import subprocess
import sys
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

SCHEMA_VERSION = "development_evidence_receipt.v1"
SCHEMA_PATH = Path(__file__).resolve().parents[1] / "docs/workflows/schemas/development-evidence-receipt.v1.schema.json"
PASSING_DISPOSITIONS = {"locally_verified", "domain_verified", "integration_verified", "final_candidate_pass"}
UI_EVIDENCE_TYPES = {"browser", "screenshot", "interaction", "mobile", "desktop"}
VISUAL_EVIDENCE_TYPES = {"screenshot"}
INTERACTION_EVIDENCE_TYPES = {"browser", "interaction"}
VERDICT_RECEIPTS = {"domain_review", "veto", "veto_lift", "final_candidate_review"}
EXCLUDED_CLAIMS = ["commit", "push", "pull_request", "merge", "deployment", "release"]
DECISION_LINE = re.compile(r"^CDO_DECISION:\s*(PASS|VETO|LIFT)\s*$", re.MULTILINE)
SUPERSEDES_LINE = re.compile(r"^CDO_SUPERSEDES:\s*(.*?)\s*$", re.MULTILINE)
RECEIPT_ID_PATTERN = re.compile(r"^dev-evidence-[0-9a-f]{64}$")


class EvidenceError(ValueError):
    """A deterministic schema or semantic validation failure."""


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_utc(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise EvidenceError(f"timestamp is not ISO-8601: {value}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
        raise EvidenceError(f"timestamp is not UTC: {value}")
    return parsed


def _git(repo: Path, *args: str, text: bool = True) -> str | bytes:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=text,
    )
    if result.returncode:
        stderr = result.stderr if text else result.stderr.decode("utf-8", "replace")
        raise EvidenceError(f"git {' '.join(args)} failed: {stderr.strip()}")
    return result.stdout


def resolve_repo(path: str | Path) -> Path:
    candidate = Path(path).expanduser().resolve()
    top = Path(str(_git(candidate, "rev-parse", "--show-toplevel")).strip()).resolve()
    if top != candidate:
        raise EvidenceError(f"--repo must be the Git top level: expected {top}, got {candidate}")
    return top


def _index_identity(repo: Path, relative: str) -> dict[str, str] | None:
    raw = _git(repo, "ls-files", "--stage", "-z", "--", relative, text=False)
    assert isinstance(raw, bytes)
    records = [record for record in raw.split(b"\0") if record]
    exact: list[dict[str, str]] = []
    for record in records:
        metadata, separator, raw_path = record.partition(b"\t")
        if not separator:
            continue
        path = raw_path.decode("utf-8", "surrogateescape")
        if path != relative:
            continue
        mode, object_id, stage = metadata.decode("ascii").split()
        exact.append({"mode": mode, "object": object_id, "stage": stage})
    if not exact:
        return None
    if len(exact) != 1:
        return {"mode": "unmerged", "object": sha256_bytes(canonical_bytes(exact)), "stage": "multiple"}
    return exact[0]


def _worktree_identity(repo: Path, relative: str) -> dict[str, Any]:
    path = repo / relative
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return {"kind": "absent", "mode": None, "sha256": None, "link_target": None, "submodule_head": None, "submodule_dirty_digest": None}
    mode = format(stat.S_IMODE(metadata.st_mode), "04o")
    if stat.S_ISLNK(metadata.st_mode):
        target = os.readlink(path)
        return {"kind": "symlink", "mode": mode, "sha256": sha256_bytes(target.encode("utf-8", "surrogateescape")), "link_target": target, "submodule_head": None, "submodule_dirty_digest": None}
    if stat.S_ISREG(metadata.st_mode):
        return {"kind": "file", "mode": mode, "sha256": sha256_file(path), "link_target": None, "submodule_head": None, "submodule_dirty_digest": None}
    if stat.S_ISDIR(metadata.st_mode):
        marker = path / ".git"
        if marker.exists():
            head = str(_git(path, "rev-parse", "HEAD")).strip()
            status_bytes = _git(path, "status", "--porcelain=v1", "-z", "--untracked-files=all", text=False)
            assert isinstance(status_bytes, bytes)
            if status_bytes:
                raise EvidenceError(
                    f"dirty submodule candidates are unsupported; clean or separately freeze {relative}"
                )
            return {"kind": "submodule", "mode": mode, "sha256": None, "link_target": None, "submodule_head": head, "submodule_dirty_digest": sha256_bytes(b"")}
        return {"kind": "directory", "mode": mode, "sha256": None, "link_target": None, "submodule_head": None, "submodule_dirty_digest": None}
    return {"kind": "other", "mode": mode, "sha256": None, "link_target": None, "submodule_head": None, "submodule_dirty_digest": None}


def dirty_entries(repo: Path) -> list[dict[str, Any]]:
    """Return dirty paths bound to index blobs/modes and worktree content/types."""
    raw = _git(repo, "status", "--porcelain=v1", "-z", "--untracked-files=all", text=False)
    assert isinstance(raw, bytes)
    fields = raw.split(b"\0")
    entries: list[dict[str, Any]] = []
    index = 0
    while index < len(fields) and fields[index]:
        record = fields[index].decode("utf-8", "surrogateescape")
        index += 1
        if len(record) < 4:
            raise EvidenceError(f"unrecognized git status record: {record!r}")
        status, path = record[:2], record[3:]
        item: dict[str, Any] = {
            "status": status,
            "path": path,
            "index": _index_identity(repo, path),
            "worktree": _worktree_identity(repo, path),
        }
        if "R" in status or "C" in status:
            if index >= len(fields) or not fields[index]:
                raise EvidenceError(f"rename/copy status lacks origin: {record!r}")
            item["old_path"] = fields[index].decode("utf-8", "surrogateescape")
            index += 1
        entries.append(item)
    return sorted(entries, key=lambda item: (item["path"], item.get("old_path", ""), item["status"]))


def repository_identity(repo: Path, base_ref: str = "HEAD") -> dict[str, Any]:
    head = str(_git(repo, "rev-parse", "HEAD")).strip()
    base = str(_git(repo, "rev-parse", f"{base_ref}^{{commit}}")).strip()
    tree = str(_git(repo, "rev-parse", "HEAD^{tree}")).strip()
    entries = dirty_entries(repo)
    dirty_digest = sha256_bytes(canonical_bytes(entries))
    candidate_payload = {
        "base_commit": base,
        "head_commit": head,
        "head_tree": tree,
        "dirty_digest": dirty_digest,
    }
    return {
        "path": str(repo),
        "base_commit": base,
        "head_commit": head,
        "head_tree": tree,
        "dirty": {"is_dirty": bool(entries), "entries": entries, "digest": dirty_digest},
        "candidate_id": f"candidate-{sha256_bytes(canonical_bytes(candidate_payload))}",
    }


def _within_repo(repo: Path, raw_path: str, *, must_exist: bool = True) -> Path:
    path = Path(raw_path)
    resolved = path.resolve() if path.is_absolute() else (repo / path).resolve()
    try:
        resolved.relative_to(repo)
    except ValueError as exc:
        raise EvidenceError(f"authority path escapes repository: {raw_path}") from exc
    if must_exist and not resolved.is_file():
        raise EvidenceError(f"required file does not exist: {resolved}")
    return resolved


def authority_reference(repo: Path, value: Any) -> dict[str, str]:
    raw_path = value["path"] if isinstance(value, dict) else value
    path = _within_repo(repo, str(raw_path))
    return {"path": path.relative_to(repo).as_posix(), "sha256": sha256_file(path)}


def _normalized_mutable_path(raw: str) -> PurePosixPath:
    path = PurePosixPath(raw)
    if path.is_absolute() or ".." in path.parts or str(path) in {"", "."}:
        raise EvidenceError(f"unsafe mutable path: {raw!r}")
    return path


def _paths_overlap(left: PurePosixPath, right: PurePosixPath) -> bool:
    return left == right or left in right.parents or right in left.parents


def validate_path_ownership(contributors: Iterable[dict[str, Any]]) -> None:
    owners: list[tuple[str, PurePosixPath]] = []
    seen_owners: set[str] = set()
    for contributor in contributors:
        owner = str(contributor.get("name", "<unnamed>"))
        if owner in seen_owners:
            raise EvidenceError(f"duplicate contributor identity: {owner}")
        seen_owners.add(owner)
        for raw in contributor.get("mutable_paths", []):
            path = _normalized_mutable_path(str(raw))
            for other_owner, other_path in owners:
                if _paths_overlap(path, other_path):
                    raise EvidenceError(
                        f"mutable path ownership overlaps: {owner}:{path} and {other_owner}:{other_path}"
                    )
            owners.append((owner, path))


def _schema_validate(receipt: dict[str, Any]) -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    try:
        import jsonschema
    except ImportError as exc:
        raise EvidenceError("jsonschema is required for Draft 2020-12 validation") from exc
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    errors = sorted(validator.iter_errors(receipt), key=lambda error: list(error.absolute_path))
    if errors:
        error = errors[0]
        location = ".".join(str(part) for part in error.absolute_path) or "<root>"
        raise EvidenceError(f"schema validation failed at {location}: {error.message}")


def acceptance_ids_from_map(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    ids = set(re.findall(r"\b[A-Z][A-Z0-9_-]*-A\d+\b", text))
    if not ids:
        raise EvidenceError(f"acceptance map contains no acceptance IDs: {path}")
    return ids


def acceptance_capability_links_from_map(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    links: dict[str, str] = {}
    for acceptance_id, capability_id in re.findall(
        r"^\|\s*([A-Z][A-Z0-9_-]*-A\d+)\s*\|\s*([A-Z][A-Z0-9_-]*-\d+)\s*\|",
        text,
        re.MULTILINE,
    ):
        prior = links.setdefault(acceptance_id, capability_id)
        if prior != capability_id:
            raise EvidenceError(f"acceptance map contains conflicting capability links: {acceptance_id}")
    ids = acceptance_ids_from_map(path)
    missing = ids - set(links)
    if missing:
        raise EvidenceError(f"acceptance map lacks canonical capability links: {sorted(missing)}")
    return links


def required_veto_receipt_ids_from_map(path: Path) -> set[str]:
    """Return deletion-evident predecessor veto IDs pinned by authority."""
    text = path.read_text(encoding="utf-8")
    ids = set(re.findall(r"^REQUIRED_VETO_RECEIPT:\s*(dev-evidence-[0-9a-f]{64})\s*$", text, re.MULTILINE))
    return ids


def required_final_decisions_from_map(path: Path) -> dict[str, str]:
    """Return candidate-current named decisions pinned by canonical authority."""
    text = path.read_text(encoding="utf-8")
    decisions: dict[str, str] = {}
    for profile, status in re.findall(
        r"^REQUIRED_FINAL_DECISION:\s*([a-z][a-z0-9_-]*)=(pass|lift|veto)\s*$",
        text,
        re.MULTILINE,
    ):
        prior = decisions.setdefault(profile, status)
        if prior != status:
            raise EvidenceError(f"authority contains conflicting required decision: {profile}")
    return decisions


def required_evidence_policies_from_map(path: Path) -> dict[str, set[str]]:
    """Return acceptance-specific evidence references pinned by authority."""
    text = path.read_text(encoding="utf-8")
    policies: dict[str, set[str]] = {}
    for acceptance_id, raw_refs in re.findall(
        r"^REQUIRED_EVIDENCE_POLICY:\s*([A-Z][A-Z0-9_-]*-A\d+)=(\S(?:.*\S)?)\s*$",
        text,
        re.MULTILINE,
    ):
        refs = {value for value in re.split(r"[\s,]+", raw_refs) if value}
        if not refs or any(
            not re.fullmatch(r"(?:command|artifact|attribution):[A-Za-z0-9._-]+", ref)
            for ref in refs
        ):
            raise EvidenceError(f"authority contains malformed evidence policy: {acceptance_id}")
        if acceptance_id in policies:
            raise EvidenceError(f"authority contains duplicate evidence policy: {acceptance_id}")
        policies[acceptance_id] = refs
    return policies


def capability_ids_from_register(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    ids = set(re.findall(r"\b[A-Z][A-Z0-9_-]*-\d+\b", text))
    if not ids:
        raise EvidenceError(f"capability register contains no capability IDs: {path}")
    return ids


def _evidence_path(raw: str) -> Path:
    supplied = Path(raw).expanduser()
    if supplied.is_symlink():
        raise EvidenceError(f"evidence file cannot be a symlink: {raw}")
    path = supplied.resolve()
    if not path.is_file():
        raise EvidenceError(f"evidence file does not exist: {raw}")
    return path


def _verify_file_digest(path: str, expected: str, label: str) -> Path:
    resolved = _evidence_path(path)
    actual = sha256_file(resolved)
    if actual != expected:
        raise EvidenceError(f"{label} content digest differs: {path}")
    return resolved


def _unique_index(rows: list[dict[str, Any]], prefix: str) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for row in rows:
        key = row["id"]
        if key in indexed:
            raise EvidenceError(f"duplicate {prefix} evidence ID: {key}")
        indexed[key] = row
    return indexed


def _valid_png(data: bytes) -> bool:
    """Validate the strict, non-interlaced core PNG subset accepted as evidence."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return False
    offset = 8
    ihdr: tuple[int, int, int, int] | None = None
    palette_entries: int | None = None
    palette_data: bytes | None = None
    idat = bytearray()
    saw_idat = False
    idat_ended = False
    saw_iend = False
    allowed_chunks = {b"IHDR", b"PLTE", b"IDAT", b"IEND"}
    while offset + 12 <= len(data):
        length = struct.unpack(">I", data[offset:offset + 4])[0]
        chunk_type = data[offset + 4:offset + 8]
        end = offset + 12 + length
        if end > len(data) or chunk_type not in allowed_chunks:
            return False
        chunk_data = data[offset + 8:offset + 8 + length]
        expected_crc = struct.unpack(">I", data[offset + 8 + length:end])[0]
        if zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF != expected_crc:
            return False
        if chunk_type == b"IHDR":
            if ihdr is not None or length != 13 or offset != 8:
                return False
            width, height, bit_depth, color_type, compression, filtering, interlace = struct.unpack(">IIBBBBB", chunk_data)
            valid_depths = {
                0: {1, 2, 4, 8, 16}, 2: {8, 16}, 3: {1, 2, 4, 8},
                4: {8, 16}, 6: {8, 16},
            }
            if (
                width == 0 or height == 0 or compression != 0 or filtering != 0
                or interlace != 0 or color_type not in valid_depths
                or bit_depth not in valid_depths[color_type]
            ):
                return False
            ihdr = (width, height, bit_depth, color_type)
        elif chunk_type == b"PLTE":
            if ihdr is None or saw_idat or palette_entries is not None:
                return False
            _, _, bit_depth, color_type = ihdr
            if color_type in {0, 4} or length < 3 or length > 768 or length % 3:
                return False
            palette_entries = length // 3
            palette_data = chunk_data
            if color_type == 3 and palette_entries > 2 ** bit_depth:
                return False
        elif chunk_type == b"IDAT":
            if ihdr is None or idat_ended:
                return False
            saw_idat = True
            idat.extend(chunk_data)
        elif chunk_type == b"IEND":
            if not saw_idat or length != 0 or end != len(data):
                return False
            saw_iend = True
            break
        if saw_idat and chunk_type not in {b"IDAT", b"IEND"}:
            idat_ended = True
        offset = end
    if ihdr is None or not saw_idat or not saw_iend:
        return False
    width, height, bit_depth, color_type = ihdr
    if color_type == 3 and palette_entries is None:
        return False
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    row_bytes = (width * channels * bit_depth + 7) // 8
    expected_size = height * (row_bytes + 1)
    if expected_size > 256 * 1024 * 1024:
        return False
    try:
        decoder = zlib.decompressobj()
        pixels = decoder.decompress(bytes(idat), expected_size + 1)
        if decoder.unconsumed_tail or len(pixels) > expected_size:
            return False
        pixels += decoder.flush(expected_size + 1 - len(pixels))
    except zlib.error:
        return False
    if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail or len(pixels) != expected_size:
        return False

    bytes_per_pixel = max(1, (channels * bit_depth + 7) // 8)
    previous = bytearray(row_bytes)
    reconstructed: list[bytearray] = []
    for row_index in range(height):
        start = row_index * (row_bytes + 1)
        filter_type = pixels[start]
        if filter_type > 4:
            return False
        raw = pixels[start + 1:start + 1 + row_bytes]
        row = bytearray(row_bytes)
        for index, value in enumerate(raw):
            left = row[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
            above = previous[index]
            upper_left = previous[index - bytes_per_pixel] if index >= bytes_per_pixel else 0
            if filter_type == 0:
                predictor = 0
            elif filter_type == 1:
                predictor = left
            elif filter_type == 2:
                predictor = above
            elif filter_type == 3:
                predictor = (left + above) // 2
            else:
                estimate = left + above - upper_left
                distances = (abs(estimate - left), abs(estimate - above), abs(estimate - upper_left))
                predictor = (left, above, upper_left)[distances.index(min(distances))]
            row[index] = (value + predictor) & 0xFF
        reconstructed.append(row)
        previous = row

    if color_type == 3:
        assert palette_entries is not None
        mask = (1 << bit_depth) - 1
        for row in reconstructed:
            for pixel in range(width):
                bit_offset = pixel * bit_depth
                byte_index = bit_offset // 8
                shift = 8 - bit_depth - (bit_offset % 8)
                if ((row[byte_index] >> shift) & mask) >= palette_entries:
                    return False
    # Valid PNG syntax alone is insufficient evidence: reject placeholder-scale
    # and uniform-pixel images before semantic reviewer judgment.
    def pixel_key(row: bytes | bytearray, pixel: int) -> bytes | int | tuple[int, ...]:
        if color_type in {0, 3} and bit_depth < 8:
            bit_offset = pixel * bit_depth
            shift = 8 - bit_depth - (bit_offset % 8)
            sample = (row[bit_offset // 8] >> shift) & ((1 << bit_depth) - 1)
            if color_type == 3:
                assert palette_data is not None
                start = sample * 3
                return tuple(palette_data[start:start + 3])
            return sample
        channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
        sample_bytes = 2 if bit_depth == 16 else 1
        start = pixel * channels * sample_bytes
        value = bytes(row[start:start + channels * sample_bytes])
        if color_type == 3:
            assert palette_data is not None
            palette_start = value[0] * 3
            return tuple(palette_data[palette_start:palette_start + 3])
        return value

    first_pixel = pixel_key(reconstructed[0], 0)
    has_distinct_pixel = any(
        pixel_key(row, pixel) != first_pixel
        for row in reconstructed
        for pixel in range(width)
    )
    if width < 16 or height < 16 or not has_distinct_pixel:
        return False
    return True


def _validate_artifact_content(record: dict[str, Any], path: Path) -> dict[str, Any] | None:
    evidence_type = record["evidence_type"]
    media_type = record["media_type"].lower()
    data = path.read_bytes()
    if evidence_type == "screenshot" or media_type.startswith("image/"):
        if media_type != "image/png" or not _valid_png(data):
            raise EvidenceError(f"UI image artifact has invalid media structure: {record['id']}")
    if evidence_type in {"browser", "interaction"} or (
        evidence_type in {"mobile", "desktop"} and media_type == "application/json"
    ):
        try:
            payload = json.loads(data)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise EvidenceError(f"interaction artifact is not valid JSON: {record['id']}") from exc
        required = {"surface", "action", "observed_result", "captured_at"}
        if not isinstance(payload, dict) or not required <= set(payload):
            raise EvidenceError(f"interaction artifact lacks observed UI fields: {record['id']}")
        for field in ("surface", "action", "captured_at"):
            if not isinstance(payload[field], str) or not payload[field].strip():
                raise EvidenceError(f"interaction artifact has empty UI field {field}: {record['id']}")
        result = payload["observed_result"]
        if not isinstance(result, dict) or set(result) != {"status", "expected", "actual"}:
            raise EvidenceError(f"interaction artifact lacks a structured observed result: {record['id']}")
        if result["status"] not in {"passed", "failed"}:
            raise EvidenceError(f"interaction artifact has invalid result status: {record['id']}")
        for field in ("expected", "actual"):
            if not isinstance(result[field], str) or not result[field].strip():
                raise EvidenceError(f"interaction artifact has empty result field {field}: {record['id']}")
        return payload
    return None


def _structured_profile_decision(text: str) -> tuple[str, set[str]]:
    decisions = DECISION_LINE.findall(text)
    if len(decisions) != 1:
        raise EvidenceError("profile processing output must contain exactly one CDO_DECISION line")
    decision = decisions[0].lower()
    supersedes_lines = SUPERSEDES_LINE.findall(text)
    if len(supersedes_lines) > 1:
        raise EvidenceError("profile processing output contains conflicting CDO_SUPERSEDES lines")
    supersedes: set[str] = set()
    if supersedes_lines:
        tokens = [token for token in re.split(r"[\s,]+", supersedes_lines[0].strip()) if token]
        if any(not RECEIPT_ID_PATTERN.fullmatch(token) for token in tokens):
            raise EvidenceError("profile processing output contains malformed superseded receipt IDs")
        supersedes = set(tokens)
    if decision == "lift" and not supersedes:
        raise EvidenceError("profile LIFT decision must contain CDO_SUPERSEDES")
    if decision != "lift" and supersedes:
        raise EvidenceError("only a profile LIFT decision may contain CDO_SUPERSEDES")
    return decision, supersedes


def _structured_external_state(
    record: dict[str, Any], path: Path, claim: str, value: str,
    candidate_head: str, receipt_created_at: str,
) -> None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError(f"external-state evidence is not structured JSON: {claim}") from exc
    if not isinstance(payload, dict) or payload.get("claim") != claim or payload.get("observed") is not True:
        raise EvidenceError(f"external-state evidence lacks an exact observed claim: {claim}")
    requirements = {
        "commit": {"commit_sha": value},
        "push": {"remote_sha": value, "remote": str, "branch": str},
        "pull_request": {"url": value, "number": int, "state": str, "head_sha": str, "base_branch": str},
        "merge": {"commit_sha": value, "target_branch": str, "merged_at": str},
        "deployment": {"deployment_id": value, "environment": str, "status": str, "source_commit": str},
        "release": {"tag": value, "release_id": str, "status": str, "url": str, "source_commit": str},
    }[claim]
    for key, expected in requirements.items():
        actual = payload.get(key)
        if isinstance(expected, type):
            if not isinstance(actual, expected) or (expected is str and not actual):
                raise EvidenceError(f"external-state evidence lacks structured field: {claim}.{key}")
        elif actual != expected:
            raise EvidenceError(f"external-state evidence value mismatch: {claim}.{key}")
    sha_fields = {
        "commit": ("commit_sha",), "push": ("remote_sha",),
        "pull_request": ("head_sha",), "merge": ("commit_sha",),
        "deployment": ("source_commit",), "release": ("source_commit",),
    }[claim]
    if any(not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", payload[field]) for field in sha_fields):
        raise EvidenceError(f"external-state evidence contains a malformed commit identity: {claim}")
    allowed_states = {
        "pull_request": {"open", "closed", "merged"},
        "deployment": {"pending", "in_progress", "succeeded", "failed", "cancelled", "rolled_back"},
        "release": {"draft", "published", "failed", "deleted"},
    }
    if claim in allowed_states:
        field = "state" if claim == "pull_request" else "status"
        if payload[field] not in allowed_states[claim]:
            raise EvidenceError(f"external-state evidence has an invalid state: {claim}.{field}")
    if claim in {"pull_request", "release"} and not re.fullmatch(r"https://[^\s]+", payload["url"]):
        raise EvidenceError(f"external-state evidence has an invalid URL: {claim}.url")
    if claim == "pull_request" and (type(payload["number"]) is not int or payload["number"] <= 0):
        raise EvidenceError("external-state evidence has an invalid pull-request number")
    if claim == "merge":
        _parse_utc(payload["merged_at"])
    observed_at = payload.get("observed_at")
    if not isinstance(observed_at, str):
        raise EvidenceError(f"external-state evidence lacks structured field: {claim}.observed_at")
    observed = _parse_utc(observed_at)
    created = _parse_utc(receipt_created_at)
    if observed > created + timedelta(minutes=5) or created - observed > timedelta(hours=24):
        raise EvidenceError(f"external-state evidence is stale or future-dated: {claim}")
    candidate_field = {
        "commit": "commit_sha", "push": "remote_sha", "pull_request": "head_sha",
        "merge": "commit_sha", "deployment": "source_commit", "release": "source_commit",
    }[claim]
    if payload[candidate_field] != candidate_head:
        raise EvidenceError(f"external-state evidence is bound to a different candidate head: {claim}")


def _verify_profile_processing(repo: Path, record: dict[str, Any]) -> str:
    hermes_root = repo.parent
    if record["source"] == "profile_session_db":
        session_id = record.get("session_id")
        if not session_id:
            raise EvidenceError("profile_session_db attribution requires session_id")
        database = hermes_root / "profiles" / record["profile"].lower() / "state.db"
        token = session_id
    else:
        raise EvidenceError(
            "b2b_state_db attribution is unsupported without a trusted destination-profile assistant-output binding"
        )
    if not database.is_file():
        raise EvidenceError(f"profile processing database does not exist for {record['profile']}")
    connection = sqlite3.connect(f"file:{database}?mode=ro", uri=True)
    try:
        exists = connection.execute("SELECT 1 FROM sessions WHERE id = ?", (token,)).fetchone()
        rows = connection.execute(
            "SELECT content FROM messages WHERE session_id = ? AND role = 'assistant' ORDER BY id",
            (token,),
        ).fetchall()
    finally:
        connection.close()
    if not exists:
        raise EvidenceError(f"no real profile processing record found for attribution {record['id']}")
    text = "\n".join(str(row[0] or "") for row in rows)
    for expected in (record["profile"], record["candidate_id"], token):
        if expected not in text:
            raise EvidenceError(f"profile processing record lacks candidate-bound token: {expected}")
    return text


def _legacy_structured_profile_decision(text: str, actor: dict[str, Any], candidate_id: str) -> str:
    """Parse the exact JSON decision used by authority-pinned pre-v1 vetoes."""
    decisions: list[str] = []
    for line in text.splitlines():
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        if (
            str(payload.get("profile", "")).lower() == str(actor.get("profile", "")).lower()
            and payload.get("session_id") == actor.get("session_id")
            and payload.get("candidate_id") == candidate_id
            and payload.get("decision") in {"PASS", "VETO", "LIFT"}
        ):
            decisions.append(str(payload["decision"]).lower())
    if len(decisions) != 1:
        raise EvidenceError("legacy profile processing lacks one exact candidate-bound JSON decision")
    return decisions[0]


def _verify_registered_review_attribution(
    repo: Path,
    prior: dict[str, Any],
    legacy_veto_ids: set[str],
) -> None:
    actor = prior["actor"]
    if actor["kind"] != "named_profile" or not actor.get("profile"):
        raise EvidenceError(f"registered verdict lacks named-profile authority: {prior['receipt_id']}")
    records = {row["id"]: row for row in prior["attribution_evidence"]}
    outputs: list[str] = []
    for reference in actor.get("attribution_refs", []):
        kind, separator, key = reference.partition(":")
        if kind != "attribution" or not separator or key not in records:
            raise EvidenceError(f"registered verdict has unresolved attribution: {prior['receipt_id']}")
        record = records[key]
        path = _verify_file_digest(record["path"], record["sha256"], f"registered attribution {key}")
        summary = path.read_text(encoding="utf-8", errors="replace")
        token = record.get("session_id") or record.get("trace_id")
        for expected in (record["profile"], record["candidate_id"], token):
            if not expected or expected not in summary:
                raise EvidenceError(f"registered attribution lacks bound token: {prior['receipt_id']}")
        if record["profile"].lower() != actor["profile"].lower():
            raise EvidenceError(f"registered attribution profile mismatch: {prior['receipt_id']}")
        if actor.get("session_id") and record.get("session_id") != actor["session_id"]:
            raise EvidenceError(f"registered attribution session mismatch: {prior['receipt_id']}")
        if actor.get("trace_id") and record.get("trace_id") != actor["trace_id"]:
            raise EvidenceError(f"registered attribution trace mismatch: {prior['receipt_id']}")
        if record["candidate_id"] != prior["repository"]["candidate_id"]:
            raise EvidenceError(f"registered attribution candidate mismatch: {prior['receipt_id']}")
        outputs.append(_verify_profile_processing(repo, record))
    if not outputs:
        raise EvidenceError(f"registered verdict lacks attribution evidence: {prior['receipt_id']}")
    combined = "\n".join(outputs)
    if prior["receipt_id"] in legacy_veto_ids and prior["decision"]["status"] == "veto":
        decision = _legacy_structured_profile_decision(combined, actor, prior["repository"]["candidate_id"])
        supersedes: set[str] = set()
    else:
        decision, supersedes = _structured_profile_decision(combined)
    if decision != prior["decision"]["status"] or supersedes != set(prior["decision"]["supersedes"]):
        raise EvidenceError(f"registered profile decision differs from receipt: {prior['receipt_id']}")


def review_registry_snapshot(repo: Path, exclude_receipt_id: str | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    root = repo / ".hermes-work" / "evidence"
    entries: list[dict[str, str]] = []
    receipts: list[dict[str, Any]] = []
    if root.exists():
        for path in sorted(root.rglob("*.json")):
            receipt = load_receipt(path)
            _schema_validate(receipt)
            verify_receipt_id(receipt)
            if receipt["receipt_id"] == exclude_receipt_id:
                continue
            entries.append({
                "receipt_id": receipt["receipt_id"],
                "path": path.relative_to(root).as_posix(),
                "sha256": sha256_file(path),
            })
            receipts.append(receipt)
    entries.sort(key=lambda item: (item["receipt_id"], item["path"]))
    return ({
        "root": ".hermes-work/evidence",
        "receipt_ids": sorted(item["receipt_id"] for item in entries),
        "digest": sha256_bytes(canonical_bytes(entries)),
    }, receipts)


def semantic_validate(
    receipt: dict[str, Any],
    acceptance_map: Path | None = None,
    capability_register: Path | None = None,
) -> None:
    repo = Path(receipt["repository"]["path"]).resolve()
    validate_path_ownership(receipt["delegated_contributors"])

    listed_ids = set(receipt["acceptance_ids"])
    observation_rows = receipt["observations"]
    observed_ids = {item["acceptance_id"] for item in observation_rows}
    if len(observed_ids) != len(observation_rows):
        raise EvidenceError("duplicate acceptance observations are not allowed")
    if not observed_ids <= listed_ids:
        raise EvidenceError(f"observations reference acceptance IDs absent from receipt: {sorted(observed_ids - listed_ids)}")

    known_acceptance: set[str] | None = None
    canonical_links: dict[str, str] | None = None
    if acceptance_map is not None:
        known_acceptance = acceptance_ids_from_map(acceptance_map)
        canonical_links = acceptance_capability_links_from_map(acceptance_map)
        unknown = listed_ids - known_acceptance
        if unknown:
            raise EvidenceError(f"unknown acceptance IDs: {sorted(unknown)}")
        reference = receipt["authority_references"]["acceptance_map"]
        if reference["path"] != acceptance_map.resolve().relative_to(Path(receipt["repository"]["path"]).resolve()).as_posix():
            raise EvidenceError("acceptance-map path differs from receipt authority reference")
        if reference["sha256"] != sha256_file(acceptance_map):
            raise EvidenceError("acceptance-map digest differs from receipt authority reference")

    if capability_register is not None:
        known_capabilities = capability_ids_from_register(capability_register)
        unknown_capabilities = set(receipt["capability_ids"]) - known_capabilities
        if unknown_capabilities:
            raise EvidenceError(f"unknown capability IDs: {sorted(unknown_capabilities)}")
        reference = receipt["authority_references"]["capability_register"]
        if reference["path"] != capability_register.resolve().relative_to(Path(receipt["repository"]["path"]).resolve()).as_posix():
            raise EvidenceError("capability-register path differs from receipt authority reference")
        if reference["sha256"] != sha256_file(capability_register):
            raise EvidenceError("capability-register digest differs from receipt authority reference")

    links = receipt["acceptance_capability_links"]
    linked_acceptance = [link["acceptance_id"] for link in links]
    if len(set(linked_acceptance)) != len(linked_acceptance) or set(linked_acceptance) != listed_ids:
        raise EvidenceError("acceptance-capability links must map every acceptance row exactly once")
    capability_ids = set(receipt["capability_ids"])
    if any(link["capability_id"] not in capability_ids for link in links):
        raise EvidenceError("acceptance-capability link references a capability absent from the receipt")
    if canonical_links is not None:
        wrong_links = [
            link for link in links
            if canonical_links.get(link["acceptance_id"]) != link["capability_id"]
        ]
        if wrong_links:
            raise EvidenceError(f"acceptance-capability links differ from canonical authority: {wrong_links}")

    commands = _unique_index(receipt["commands"], "command")
    artifacts = _unique_index(receipt["artifacts"], "artifact")
    attributions = _unique_index(receipt["attribution_evidence"], "attribution")
    for command in commands.values():
        _verify_file_digest(command["output_path"], command["output_sha256"], f"command {command['id']} output")
    artifact_payloads: dict[str, dict[str, Any] | None] = {}
    for artifact in artifacts.values():
        path = _verify_file_digest(artifact["path"], artifact["sha256"], f"artifact {artifact['id']}")
        artifact_payloads[artifact["id"]] = _validate_artifact_content(artifact, path)
    processing_outputs: dict[str, str] = {}
    for attribution in attributions.values():
        path = _verify_file_digest(attribution["path"], attribution["sha256"], f"attribution {attribution['id']}")
        text = path.read_text(encoding="utf-8", errors="replace")
        for token in (attribution["profile"], attribution["candidate_id"]):
            if token not in text:
                raise EvidenceError(f"attribution {attribution['id']} does not contain bound token: {token}")
        session_or_trace = attribution.get("session_id") or attribution.get("trace_id")
        if not session_or_trace or session_or_trace not in text:
            raise EvidenceError(f"attribution {attribution['id']} lacks its session/trace token")
        processing_outputs[attribution["id"]] = _verify_profile_processing(repo, attribution)

    actual_registry, registry_receipts = review_registry_snapshot(repo, receipt.get("receipt_id"))
    if receipt["receipt_type"] == "final_candidate_review" and receipt["review_registry"] != actual_registry:
        raise EvidenceError("review registry differs from the content-addressed evidence root")

    def resolve_reference(reference: str) -> tuple[str, dict[str, Any]]:
        kind, separator, key = reference.partition(":")
        indexes = {"command": commands, "artifact": artifacts, "attribution": attributions}
        if not separator or kind not in indexes or key not in indexes[kind]:
            raise EvidenceError(f"evidence reference does not resolve: {reference}")
        return kind, indexes[kind][key]

    for observation in receipt["observations"]:
        resolved = [resolve_reference(reference) for reference in observation["evidence_refs"]]
        if observation["disposition"] in PASSING_DISPOSITIONS and not resolved:
            raise EvidenceError(f"passing observation lacks evidence reference: {observation['acceptance_id']}")
        actual_types = {record["evidence_type"] for kind, record in resolved if kind in {"command", "artifact"}}
        declared_types = set(observation["evidence_types"])
        if not declared_types <= actual_types:
            raise EvidenceError(
                f"observation declares evidence types not supplied by resolved records: {sorted(declared_types - actual_types)}"
            )
        if observation["disposition"] in PASSING_DISPOSITIONS:
            failed_commands = [record["id"] for kind, record in resolved if kind == "command" and record["exit_code"] != 0]
            if failed_commands:
                raise EvidenceError(f"passing observation cites failed commands: {failed_commands}")
            failed_interactions = []
            for kind, record in resolved:
                if kind != "artifact":
                    continue
                payload = artifact_payloads.get(record["id"])
                if payload is not None and payload["observed_result"]["status"] != "passed":
                    failed_interactions.append(record["id"])
            if failed_interactions:
                raise EvidenceError(f"passing observation cites failed interactions: {failed_interactions}")
        if observation["requires_ui"] and observation["disposition"] in PASSING_DISPOSITIONS:
            if not (actual_types & UI_EVIDENCE_TYPES):
                raise EvidenceError(f"UI acceptance has only backend/CLI/static evidence: {observation['acceptance_id']}")
            required_ui = set(observation["required_ui_evidence"])
            if not required_ui:
                raise EvidenceError("UI acceptance must declare visual and/or interaction evidence requirements")
            visual_records = [
                record for kind, record in resolved
                if kind == "artifact" and record["evidence_type"] in VISUAL_EVIDENCE_TYPES
            ]
            interaction_records = [
                record for kind, record in resolved
                if kind == "artifact"
                and record["evidence_type"] in INTERACTION_EVIDENCE_TYPES
                and artifact_payloads.get(record["id"]) is not None
            ]
            if "visual" in required_ui and not visual_records:
                raise EvidenceError("UI visual acceptance lacks a valid image artifact")
            if "interaction" in required_ui and not interaction_records:
                raise EvidenceError("UI interaction acceptance lacks an observed interaction artifact")
            ui_records = [record for kind, record in resolved if kind == "artifact" and record["evidence_type"] in UI_EVIDENCE_TYPES]
            for record in ui_records:
                if record.get("candidate_id") != receipt["repository"]["candidate_id"]:
                    raise EvidenceError(f"UI artifact is bound to a different candidate: {record['id']}")
                if observation["acceptance_id"] not in record.get("acceptance_ids", []):
                    raise EvidenceError(f"UI artifact is not bound to the acceptance row: {record['id']}")
                for field in ("surface", "state", "captured_at"):
                    if not record.get(field):
                        raise EvidenceError(f"UI artifact lacks claim binding {field}: {record['id']}")
                captured = _parse_utc(record["captured_at"])
                created = _parse_utc(receipt["created_at"])
                if captured > created + timedelta(minutes=5) or created - captured > timedelta(hours=24):
                    raise EvidenceError(f"UI artifact is stale or future-dated: {record['id']}")
                payload = artifact_payloads.get(record["id"])
                if payload is not None:
                    expected = {
                        "candidate_id": receipt["repository"]["candidate_id"],
                        "acceptance_id": observation["acceptance_id"],
                        "surface": record["surface"],
                        "state": record["state"],
                        "captured_at": record["captured_at"],
                    }
                    if any(payload.get(key) != value for key, value in expected.items()):
                        raise EvidenceError(f"interaction artifact claim binding differs: {record['id']}")
                    if payload["observed_result"]["status"] != "passed":
                        raise EvidenceError(f"passing UI observation cites a failed interaction: {record['id']}")
        elif observation["required_ui_evidence"]:
            raise EvidenceError("non-UI observation cannot declare UI evidence requirements")

    actor = receipt["actor"]
    decision_status = receipt["decision"]["status"]
    receipt_type = receipt["receipt_type"]
    if receipt_type == "veto" and decision_status != "veto":
        raise EvidenceError("veto receipt requires decision status veto")
    if receipt_type == "veto_lift" and decision_status != "lift":
        raise EvidenceError("veto_lift receipt requires decision status lift")
    if decision_status == "lift" and receipt_type != "veto_lift":
        raise EvidenceError("decision status lift is valid only for veto_lift receipts")
    if receipt_type == "final_candidate_review" and decision_status not in {"pass", "veto"}:
        raise EvidenceError("final-candidate review requires an explicit pass or veto decision")
    if actor["kind"] == "generic_worker" and (receipt["receipt_type"] in VERDICT_RECEIPTS or receipt["decision"]["status"] != "none"):
        raise EvidenceError("generic workers cannot issue named-profile or final verdicts")
    if actor["kind"] == "generic_worker":
        forbidden = {"domain_verified", "integration_verified", "vetoed", "final_candidate_pass"}
        if receipt["receipt_type"] != "capability_checkpoint" or any(
            observation["disposition"] in forbidden for observation in receipt["observations"]
        ):
            raise EvidenceError("generic workers are limited to non-verdict capability checkpoints")

    if actor["kind"] == "named_profile":
        if not actor.get("profile") or not (actor.get("session_id") or actor.get("trace_id")):
            raise EvidenceError("named-profile actor lacks profile plus session or trace attribution")
        if not actor["attribution_refs"]:
            raise EvidenceError("named-profile actor lacks attributable evidence references")
        for reference in actor["attribution_refs"]:
            kind, record = resolve_reference(reference)
            if kind != "attribution":
                raise EvidenceError("named-profile attribution must resolve to attribution evidence")
            if record["profile"].lower() != actor["profile"].lower():
                raise EvidenceError("named-profile attribution profile mismatch")
            if record["candidate_id"] != receipt["repository"]["candidate_id"]:
                raise EvidenceError("named-profile attribution is bound to a different candidate")
            if actor.get("session_id") and record.get("session_id") != actor["session_id"]:
                raise EvidenceError("named-profile attribution session mismatch")
            if actor.get("trace_id") and record.get("trace_id") != actor["trace_id"]:
                raise EvidenceError("named-profile attribution trace mismatch")
        if receipt["decision"]["status"] in {"pass", "veto", "lift"}:
            profile_output = "\n".join(
                processing_outputs[reference.split(":", 1)[1]]
                for reference in actor["attribution_refs"]
            )
            profile_decision, profile_supersedes = _structured_profile_decision(profile_output)
            if profile_decision != receipt["decision"]["status"]:
                raise EvidenceError("profile processing output does not support the recorded decision")
            if profile_supersedes != set(receipt["decision"]["supersedes"]):
                raise EvidenceError("profile processing output supersession set differs from receipt")
    elif actor["attribution_refs"]:
        raise EvidenceError("only a named-profile actor may claim named-profile attribution")

    if receipt["receipt_type"] in {"integration_review", "final_candidate_review"}:
        if actor["kind"] == "generic_worker":
            raise EvidenceError("integration/final verdict cannot rely on generic-worker self-report")
        if not receipt["commands"] and not receipt["artifacts"]:
            raise EvidenceError("integration/final verdict requires direct command or artifact evidence")

    predecessors: dict[str, dict[str, Any]] = {}
    for predecessor in receipt["predecessor_receipts"]:
        path = _verify_file_digest(predecessor["path"], predecessor["sha256"], f"predecessor {predecessor['receipt_id']}")
        prior = load_receipt(path)
        _schema_validate(prior)
        verify_receipt_id(prior)
        expected = {
            "receipt_id": prior["receipt_id"],
            "receipt_type": prior["receipt_type"],
            "decision_status": prior["decision"]["status"],
            "actor_profile": prior["actor"].get("profile", prior["actor"]["name"]),
            "candidate_id": prior["repository"]["candidate_id"],
            "supersedes": prior["decision"]["supersedes"],
        }
        if any(predecessor[key] != value for key, value in expected.items()):
            raise EvidenceError(f"predecessor metadata does not match receipt: {predecessor['receipt_id']}")
        if predecessor["receipt_id"] in predecessors:
            raise EvidenceError(f"duplicate predecessor receipt: {predecessor['receipt_id']}")
        predecessors[predecessor["receipt_id"]] = predecessor

    if receipt["receipt_type"] == "veto_lift" or receipt["decision"]["status"] == "lift":
        superseded = set(receipt["decision"]["supersedes"])
        if not superseded:
            raise EvidenceError("veto lift must name the veto receipt it supersedes")
        for receipt_id in superseded:
            prior = predecessors.get(receipt_id)
            if prior is None or prior["decision_status"] != "veto":
                raise EvidenceError(f"veto lift does not resolve a predecessor veto: {receipt_id}")
            if prior["actor_profile"].lower() != actor.get("profile", "").lower():
                raise EvidenceError("only the profile that issued a veto may lift it")

    if receipt["receipt_type"] == "final_candidate_review":
        if actor["kind"] != "named_profile" or actor.get("profile", "").lower() != "adila":
            raise EvidenceError("final-candidate decision must be an attributable Adila review")
        denominator = receipt.get("denominator")
        if denominator is None or known_acceptance is None:
            raise EvidenceError("final-candidate validation requires the complete canonical denominator")
        assert acceptance_map is not None
        denominator_ids = set(denominator["acceptance_ids"])
        unresolved = set(denominator["unresolved_acceptance_ids"])
        if denominator_ids != known_acceptance or listed_ids != known_acceptance:
            raise EvidenceError("final-candidate denominator must exactly match the canonical acceptance map")
        evidence_policies = required_evidence_policies_from_map(acceptance_map)
        if evidence_policies:
            if set(evidence_policies) != known_acceptance:
                raise EvidenceError("final-candidate authority must define one evidence policy per acceptance row")
            for observation in receipt["observations"]:
                required_refs = evidence_policies[observation["acceptance_id"]]
                if not required_refs <= set(observation["evidence_refs"]):
                    raise EvidenceError(
                        f"final observation lacks acceptance-specific evidence: {observation['acceptance_id']}"
                    )
        if observed_ids != known_acceptance:
            raise EvidenceError("final-candidate review must contain one observation for every canonical acceptance row")
        if not unresolved <= denominator_ids:
            raise EvidenceError("unresolved denominator rows must be part of the denominator")
        applicable_reviews = [
            prior for prior in registry_receipts
            if prior["task_id"] == receipt["task_id"]
            and set(prior["capability_ids"]) & set(receipt["capability_ids"])
            and prior["receipt_type"] in VERDICT_RECEIPTS
        ]
        registry_review_ids = {prior["receipt_id"] for prior in applicable_reviews}
        required_veto_ids = required_veto_receipt_ids_from_map(acceptance_map)
        if not required_veto_ids <= registry_review_ids:
            raise EvidenceError("authoritative required veto receipts are missing from the review registry")
        if set(predecessors) != registry_review_ids:
            raise EvidenceError("final predecessor set does not equal the authoritative content-addressed review registry")
        for prior in applicable_reviews:
            _verify_registered_review_attribution(repo, prior, required_veto_ids)
        required_decisions = required_final_decisions_from_map(acceptance_map)
        for profile, status in required_decisions.items():
            matching = [
                prior for prior in applicable_reviews
                if prior["repository"]["candidate_id"] == receipt["repository"]["candidate_id"]
                and prior["actor"].get("profile", "").lower() == profile
                and prior["decision"]["status"] == status
            ]
            if not matching:
                raise EvidenceError(
                    f"authoritative current-candidate decision is missing: {profile}={status}"
                )
        vetoes = {prior["receipt_id"]: prior for prior in applicable_reviews if prior["decision"]["status"] == "veto"}
        lifted: set[str] = set()
        for prior in applicable_reviews:
            if prior["decision"]["status"] != "lift":
                continue
            if prior["repository"]["candidate_id"] != receipt["repository"]["candidate_id"]:
                continue
            for veto_id in prior["decision"]["supersedes"]:
                veto = vetoes.get(veto_id)
                if veto is None or veto["actor"].get("profile", "").lower() != prior["actor"].get("profile", "").lower():
                    raise EvidenceError(f"review registry contains an invalid veto lift: {prior['receipt_id']}")
                lifted.add(veto_id)
        active_vetoes = set(vetoes) - lifted
        if set(denominator["active_veto_receipt_ids"]) != active_vetoes:
            raise EvidenceError("active-veto denominator does not match the supplied predecessor chain")
        final_pass = receipt["decision"]["status"] == "pass"
        derived_unresolved = {
            item["acceptance_id"] for item in receipt["observations"]
            if item["disposition"] != "final_candidate_pass"
        }
        if unresolved != derived_unresolved:
            raise EvidenceError("unresolved denominator rows differ from final observation dispositions")
        if final_pass and (receipt["blockers"] or receipt["unresolved_risks"]):
            raise EvidenceError("final-candidate pass cannot retain blockers or unresolved risks")
        if final_pass and (unresolved or active_vetoes):
            raise EvidenceError("final-candidate pass cannot retain unresolved rows or active vetoes")

    observed_claims = {item["claim"] for item in receipt["observed_states"]}
    excluded = set(receipt["excluded_claims"])
    if len(observed_claims) != len(receipt["observed_states"]):
        raise EvidenceError("external-state claims cannot be duplicated")
    overlap = observed_claims & excluded
    if overlap:
        raise EvidenceError(f"external state cannot be both observed and excluded: {sorted(overlap)}")
    missing_exclusions = set(EXCLUDED_CLAIMS) - observed_claims - excluded
    if missing_exclusions:
        raise EvidenceError(f"external state is neither observed nor explicitly excluded: {sorted(missing_exclusions)}")
    for state in receipt["observed_states"]:
        kind, record = resolve_reference(state["evidence_ref"])
        if kind == "attribution":
            raise EvidenceError("external state requires independent command or artifact evidence")
        if kind == "command" and record["exit_code"] != 0:
            raise EvidenceError(f"external state cites a failed command: {record['id']}")
        evidence_type = record["evidence_type"]
        allowed = {
            "commit": {"cli"},
            "push": {"cli", "api"},
            "pull_request": {"api", "cli"},
            "merge": {"api", "cli"},
            "deployment": {"api", "cli", "backend"},
            "release": {"api", "cli"},
        }[state["claim"]]
        if evidence_type not in allowed:
            raise EvidenceError(f"external state has claim-inappropriate evidence type: {state['claim']}:{evidence_type}")
        evidence_path = Path(record["output_path"] if kind == "command" else record["path"])
        _structured_external_state(
            record, evidence_path, state["claim"], state["value"],
            receipt["repository"]["head_commit"], receipt["created_at"],
        )
        if state["claim"] == "commit" and state["value"] != receipt["repository"]["head_commit"]:
            raise EvidenceError("observed commit value differs from candidate HEAD")


def _receipt_id(receipt: dict[str, Any]) -> str:
    payload = copy.deepcopy(receipt)
    payload.pop("receipt_id", None)
    return f"dev-evidence-{sha256_bytes(canonical_bytes(payload))}"


def capture(repo: Path, input_path: Path) -> dict[str, Any]:
    supplied = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(supplied, dict):
        raise EvidenceError("capture input must be a JSON object")
    supplied.pop("receipt_id", None)
    base_ref = str(supplied.pop("repository_base_ref", "HEAD"))
    supplied["schema_version"] = SCHEMA_VERSION
    supplied["repository"] = repository_identity(repo, base_ref)

    refs = supplied.get("authority_references")
    if not isinstance(refs, dict) or set(refs) != {"capability_register", "acceptance_map"}:
        raise EvidenceError("authority_references must name capability_register and acceptance_map")
    supplied["authority_references"] = {
        "capability_register": authority_reference(repo, refs["capability_register"]),
        "acceptance_map": authority_reference(repo, refs["acceptance_map"]),
    }

    for command in supplied.get("commands", []):
        output_path = _evidence_path(command["output_path"])
        command["output_path"] = str(output_path)
        command["output_sha256"] = sha256_file(output_path)
    for artifact in supplied.get("artifacts", []):
        artifact_path = _evidence_path(artifact["path"])
        artifact["path"] = str(artifact_path)
        artifact["sha256"] = sha256_file(artifact_path)
        if artifact.get("evidence_type") in UI_EVIDENCE_TYPES:
            if artifact.get("candidate_id") != supplied["repository"]["candidate_id"]:
                raise EvidenceError("capture refuses to rebind UI evidence to a different candidate")
    for attribution in supplied.get("attribution_evidence", []):
        attribution_path = _evidence_path(attribution["path"])
        attribution["path"] = str(attribution_path)
        attribution["sha256"] = sha256_file(attribution_path)
        if attribution.get("candidate_id") != supplied["repository"]["candidate_id"]:
            raise EvidenceError("capture refuses to rebind profile attribution to a different candidate")
    predecessors: list[dict[str, Any]] = []
    for predecessor_input in supplied.get("predecessor_receipts", []):
        predecessor_path = _evidence_path(predecessor_input["path"])
        predecessor = load_receipt(predecessor_path)
        _schema_validate(predecessor)
        verify_receipt_id(predecessor)
        predecessors.append(
            {
                "receipt_id": predecessor["receipt_id"],
                "receipt_type": predecessor["receipt_type"],
                "decision_status": predecessor["decision"]["status"],
                "actor_profile": predecessor["actor"].get("profile", predecessor["actor"]["name"]),
                "candidate_id": predecessor["repository"]["candidate_id"],
                "supersedes": predecessor["decision"]["supersedes"],
                "path": str(predecessor_path),
                "sha256": sha256_file(predecessor_path),
            }
        )
    supplied["predecessor_receipts"] = predecessors
    supplied["review_registry"], _ = review_registry_snapshot(repo)
    supplied.setdefault("excluded_claims", list(EXCLUDED_CLAIMS))
    supplied.setdefault("observed_states", [])
    supplied.setdefault("attribution_evidence", [])
    supplied["receipt_id"] = _receipt_id(supplied)
    return supplied


def verify_receipt_id(receipt: dict[str, Any]) -> None:
    expected = _receipt_id(receipt)
    if receipt.get("receipt_id") != expected:
        raise EvidenceError(f"receipt ID mismatch: expected {expected}")


def verify_current(repo: Path, receipt: dict[str, Any]) -> None:
    expected = receipt["repository"]
    actual = repository_identity(repo, expected["base_commit"])
    if expected != actual:
        raise EvidenceError(
            "current repository identity differs from receipt candidate identity: "
            f"expected {expected['candidate_id']}, got {actual['candidate_id']}"
        )
    for name, reference in receipt["authority_references"].items():
        path = _within_repo(repo, reference["path"])
        if sha256_file(path) != reference["sha256"]:
            raise EvidenceError(f"current {name} differs from receipt digest: {reference['path']}")


def load_receipt(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise EvidenceError("receipt must be a JSON object")
    return value


def default_output(repo: Path, receipt: dict[str, Any]) -> Path:
    capability = receipt["capability_ids"][0]
    return repo / ".hermes-work" / "evidence" / capability / f"{receipt['receipt_id']}.json"


def write_receipt(path: Path, receipt: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = canonical_bytes(receipt)
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    temporary.write_bytes(data)
    os.replace(temporary, path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    capture_parser = subparsers.add_parser("capture", help="capture repository identity into an evidence receipt")
    capture_parser.add_argument("--repo", required=True)
    capture_parser.add_argument("--input", required=True)
    capture_parser.add_argument("--output")

    validate_parser = subparsers.add_parser("validate", help="validate schema and evidence semantics without writes")
    validate_parser.add_argument("--repo", required=True)
    validate_parser.add_argument("--receipt", required=True)
    validate_parser.add_argument("--acceptance-map", required=True)

    verify_parser = subparsers.add_parser("verify-current", help="verify receipt identities against current repository state")
    verify_parser.add_argument("--repo", required=True)
    verify_parser.add_argument("--receipt", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        repo = resolve_repo(args.repo)
        if args.command == "capture":
            receipt = capture(repo, Path(args.input).expanduser().resolve())
            _schema_validate(receipt)
            acceptance_map = _within_repo(repo, receipt["authority_references"]["acceptance_map"]["path"])
            capability_register = _within_repo(repo, receipt["authority_references"]["capability_register"]["path"])
            semantic_validate(receipt, acceptance_map, capability_register)
            output = Path(args.output).expanduser().resolve() if args.output else default_output(repo, receipt)
            write_receipt(output, receipt)
            print(json.dumps({"status": "captured", "receipt_id": receipt["receipt_id"], "candidate_id": receipt["repository"]["candidate_id"], "output": str(output)}, sort_keys=True))
            return 0

        receipt = load_receipt(Path(args.receipt).expanduser().resolve())
        _schema_validate(receipt)
        verify_receipt_id(receipt)
        if args.command == "validate":
            acceptance_map = _within_repo(repo, args.acceptance_map)
            expected_map = _within_repo(repo, receipt["authority_references"]["acceptance_map"]["path"])
            if acceptance_map != expected_map:
                raise EvidenceError("--acceptance-map does not match the receipt authority reference")
            capability_register = _within_repo(repo, receipt["authority_references"]["capability_register"]["path"])
            verify_current(repo, receipt)
            semantic_validate(receipt, acceptance_map, capability_register)
            print(json.dumps({"status": "valid", "receipt_id": receipt["receipt_id"]}, sort_keys=True))
            return 0

        acceptance_map = _within_repo(repo, receipt["authority_references"]["acceptance_map"]["path"])
        capability_register = _within_repo(repo, receipt["authority_references"]["capability_register"]["path"])
        semantic_validate(receipt, acceptance_map, capability_register)
        verify_current(repo, receipt)
        print(json.dumps({"status": "current", "receipt_id": receipt["receipt_id"], "candidate_id": receipt["repository"]["candidate_id"]}, sort_keys=True))
        return 0
    except (EvidenceError, json.JSONDecodeError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
