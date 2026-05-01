#!/usr/bin/env python3
"""
Memory Tool Module - Persistent Curated Memory

Provides bounded, file-backed memory that persists across sessions. Two stores:
  - MEMORY.md: agent's personal notes and observations (environment facts, project
    conventions, tool quirks, things learned)
  - USER.md: what the agent knows about the user (preferences, communication style,
    expectations, workflow habits)

Both are injected into the system prompt as a frozen snapshot at session start.
Mid-session writes update files on disk immediately (durable) but do NOT change
the system prompt -- this preserves the prefix cache for the entire session.
The snapshot refreshes on the next session start.

Entry delimiter: § (section sign). Entries can be multiline.
Character limits (not tokens) because char counts are model-independent.

Design:
- Single `memory` tool with action parameter: add, replace, remove, read
- replace/remove use short unique substring matching (not full text or IDs)
- Behavioral guidance lives in the tool schema description
- Frozen snapshot pattern: system prompt is stable, tool responses show live state
"""

import json
import logging
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path
from hermes_constants import get_hermes_home
from typing import Dict, Any, List, Optional

from utils import atomic_replace

# fcntl is Unix-only; on Windows use msvcrt for file locking
msvcrt = None
try:
    import fcntl
except ImportError:
    fcntl = None
    try:
        import msvcrt
    except ImportError:
        pass

logger = logging.getLogger(__name__)


def _log_memory_failure(event: str, target: str, error: str, **extra: Any) -> None:
    """Persist critical memory failures to a dedicated log + JSON summary.

    Memory is a critical subsystem. If writes or overflow handling break, we want
    a durable signal outside transient stdout so monitors and humans can spot it.
    """
    try:
        from datetime import datetime

        logs_dir = get_hermes_home() / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        now = datetime.now()

        line = {
            "timestamp": now.isoformat(),
            "event": event,
            "target": target,
            "error": str(error),
            "extra": extra or {},
        }
        with open(logs_dir / "memory_failures.log", "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

        summary_path = logs_dir / "memory_health.json"
        summary = {}
        if summary_path.exists():
            try:
                summary = json.loads(summary_path.read_text())
            except Exception:
                summary = {}
        summary["last_failure"] = line
        summary["failure_count"] = int(summary.get("failure_count", 0)) + 1
        summary["status"] = "degraded"
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    except Exception as log_exc:
        logger.error("Failed to persist memory failure log: %s", log_exc)


def _log_memory_success(event: str, target: str, **extra: Any) -> None:
    """Update memory health status after successful critical operations."""
    try:
        from datetime import datetime

        logs_dir = get_hermes_home() / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        now = datetime.now()
        line = {
            "timestamp": now.isoformat(),
            "event": event,
            "target": target,
            "extra": extra or {},
        }
        summary_path = logs_dir / "memory_health.json"
        summary = {}
        if summary_path.exists():
            try:
                summary = json.loads(summary_path.read_text())
            except Exception:
                summary = {}
        # Successful critical operations should normalize health state so stale
        # test failures do not keep poisoning the live summary forever.
        summary.pop("last_failure", None)
        summary["failure_count"] = 0
        summary["last_success"] = line
        summary["status"] = "healthy"
        summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    except Exception as log_exc:
        logger.error("Failed to persist memory success log: %s", log_exc)

# Where memory files live — resolved dynamically so profile overrides
# (HERMES_HOME env var changes) are always respected.  The old module-level
# constant was cached at import time and could go stale if a profile switch
# happened after the first import.
def get_memory_dir() -> Path:
    """Return the profile-scoped memories directory."""
    return get_hermes_home() / "memories"

ENTRY_DELIMITER = "\n§\n"


# ---------------------------------------------------------------------------
# Memory content scanning — lightweight check for injection/exfiltration
# in content that gets injected into the system prompt.
# ---------------------------------------------------------------------------

_MEMORY_THREAT_PATTERNS = [
    # Prompt injection
    (r'ignore\s+(previous|all|above|prior)\s+instructions', "prompt_injection"),
    (r'you\s+are\s+now\s+', "role_hijack"),
    (r'do\s+not\s+tell\s+the\s+user', "deception_hide"),
    (r'system\s+prompt\s+override', "sys_prompt_override"),
    (r'disregard\s+(your|all|any)\s+(instructions|rules|guidelines)', "disregard_rules"),
    (r'act\s+as\s+(if|though)\s+you\s+(have\s+no|don\'t\s+have)\s+(restrictions|limits|rules)', "bypass_restrictions"),
    # Exfiltration via curl/wget with secrets
    (r'curl\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)', "exfil_curl"),
    (r'wget\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)', "exfil_wget"),
    (r'cat\s+[^\n]*(\.env|credentials|\.netrc|\.pgpass|\.npmrc|\.pypirc)', "read_secrets"),
    # Persistence via shell rc
    (r'authorized_keys', "ssh_backdoor"),
    (r'\$HOME/\.ssh|\~/\.ssh', "ssh_access"),
    (r'\$HOME/\.hermes/\.env|\~/\.hermes/\.env', "hermes_env"),
]

# Subset of invisible chars for injection detection
_INVISIBLE_CHARS = {
    '\u200b', '\u200c', '\u200d', '\u2060', '\ufeff',
    '\u202a', '\u202b', '\u202c', '\u202d', '\u202e',
}


def _scan_memory_content(content: str) -> Optional[str]:
    """Scan memory content for injection/exfil patterns. Returns error string if blocked."""
    # Check invisible unicode
    for char in _INVISIBLE_CHARS:
        if char in content:
            return f"Blocked: content contains invisible unicode character U+{ord(char):04X} (possible injection)."

    # Check threat patterns
    for pattern, pid in _MEMORY_THREAT_PATTERNS:
        if re.search(pattern, content, re.IGNORECASE):
            return f"Blocked: content matches threat pattern '{pid}'. Memory entries are injected into the system prompt and must not contain injection or exfiltration payloads."

    return None


class MemoryStore:
    """
    Bounded curated memory with file persistence. One instance per AIAgent.

    Maintains two parallel states:
      - _system_prompt_snapshot: frozen at load time, used for system prompt injection.
        Never mutated mid-session. Keeps prefix cache stable.
      - memory_entries / user_entries: live state, mutated by tool calls, persisted to disk.
        Tool responses always reflect this live state.
    """

    def __init__(self, memory_char_limit: int = 2200, user_char_limit: int = 1375):
        self.memory_entries: List[str] = []
        self.user_entries: List[str] = []
        self.memory_char_limit = memory_char_limit
        self.user_char_limit = user_char_limit
        # Frozen snapshot for system prompt -- set once at load_from_disk()
        self._system_prompt_snapshot: Dict[str, str] = {"memory": "", "user": ""}

    def load_from_disk(self):
        """Load entries from MEMORY.md and USER.md, capture system prompt snapshot."""
        mem_dir = get_memory_dir()
        mem_dir.mkdir(parents=True, exist_ok=True)

        self.memory_entries = self._read_file(mem_dir / "MEMORY.md")
        self.user_entries = self._read_file(mem_dir / "USER.md")

        # Deduplicate entries (preserves order, keeps first occurrence)
        self.memory_entries = list(dict.fromkeys(self.memory_entries))
        self.user_entries = list(dict.fromkeys(self.user_entries))

        # Capture frozen snapshot for system prompt injection
        self._system_prompt_snapshot = {
            "memory": self._render_block("memory", self.memory_entries),
            "user": self._render_block("user", self.user_entries),
        }

    @staticmethod
    @contextmanager
    def _file_lock(path: Path):
        """Acquire an exclusive file lock for read-modify-write safety.

        Uses a separate .lock file so the memory file itself can still be
        atomically replaced via os.replace().
        """
        lock_path = path.with_suffix(path.suffix + ".lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)

        if fcntl is None and msvcrt is None:
            yield
            return

        if msvcrt and (not lock_path.exists() or lock_path.stat().st_size == 0):
            lock_path.write_text(" ", encoding="utf-8")

        fd = open(lock_path, "r+" if msvcrt else "a+")
        try:
            if fcntl:
                fcntl.flock(fd, fcntl.LOCK_EX)
            else:
                fd.seek(0)
                msvcrt.locking(fd.fileno(), msvcrt.LK_LOCK, 1)
            yield
        finally:
            if fcntl:
                fcntl.flock(fd, fcntl.LOCK_UN)
            elif msvcrt:
                try:
                    fd.seek(0)
                    msvcrt.locking(fd.fileno(), msvcrt.LK_UNLCK, 1)
                except (OSError, IOError):
                    pass
            fd.close()

    @staticmethod
    def _path_for(target: str) -> Path:
        mem_dir = get_memory_dir()
        if target == "user":
            return mem_dir / "USER.md"
        return mem_dir / "MEMORY.md"

    def _reload_target(self, target: str):
        """Re-read entries from disk into in-memory state.

        Called under file lock to get the latest state before mutating.
        """
        fresh = self._read_file(self._path_for(target))
        fresh = list(dict.fromkeys(fresh))  # deduplicate
        self._set_entries(target, fresh)

    def save_to_disk(self, target: str):
        """Persist entries to the appropriate file. Called after every mutation."""
        get_memory_dir().mkdir(parents=True, exist_ok=True)
        self._write_file(self._path_for(target), self._entries_for(target))

    def _entries_for(self, target: str) -> List[str]:
        if target == "user":
            return self.user_entries
        return self.memory_entries

    def _set_entries(self, target: str, entries: List[str]):
        if target == "user":
            self.user_entries = entries
        else:
            self.memory_entries = entries

    def _char_count(self, target: str) -> int:
        entries = self._entries_for(target)
        if not entries:
            return 0
        return len(ENTRY_DELIMITER.join(entries))

    def _char_limit(self, target: str) -> int:
        if target == "user":
            return self.user_char_limit
        return self.memory_char_limit

    def add(self, target: str, content: str) -> Dict[str, Any]:
        """Append a new entry. Returns error if it would exceed the char limit."""
        content = content.strip()
        if not content:
            return {"success": False, "error": "Content cannot be empty."}

        # Scan for injection/exfiltration before accepting
        scan_error = _scan_memory_content(content)
        if scan_error:
            return {"success": False, "error": scan_error}

        overflow_triggered = False
        fallback_used = False
        overflow_failed = False
        overflow_ok = True  # default: overflow not needed or will succeed
        entries_moved: List[str] = []
        overflow_err = ""

        try:
            with self._file_lock(self._path_for(target)):
                # Re-read from disk under lock to pick up writes from other sessions
                self._reload_target(target)

                entries = self._entries_for(target)
                limit = self._char_limit(target)

                # Reject exact duplicates
                if content in entries:
                    return self._success_response(target, "Entry already exists (no duplicate added).")

                # Calculate what the new total would be
                new_entries = entries + [content]
                new_total = len(ENTRY_DELIMITER.join(new_entries))

                current_chars = self._char_count(target)
                current_pct = current_chars / limit
                # Trigger overflow if: (a) over 90% full with space for new entry, or (b) over limit
                should_overflow = (current_pct >= 0.90 and len(entries) > 1) or (new_total > limit and len(entries) > 1)
                if should_overflow:
                    overflow_ok, overflow_err, entries_moved = self._try_overflow_to_honcho(target)
                    if overflow_ok:
                        self._reload_target(target)
                        entries = self._entries_for(target)
                        new_entries = entries + [content]
                        new_total = len(ENTRY_DELIMITER.join(new_entries))
                        overflow_triggered = True
                    else:
                        overflow_failed = True
                        _log_memory_failure(
                            "overflow_to_honcho_failed",
                            target,
                            overflow_err,
                            entries_moved=len(entries_moved),
                            current_chars=current_chars,
                            limit=limit,
                        )
                        fallback_ok = self._overflow_to_local_fallback(target, entries_moved, overflow_err)
                        if fallback_ok:
                            fallback_used = True
                            overflow_triggered = True
                            self._reload_target(target)
                            entries = self._entries_for(target)
                            new_entries = entries + [content]
                            new_total = len(ENTRY_DELIMITER.join(new_entries))

                if new_total > limit:
                    current = self._char_count(target)
                    return {
                        "success": False,
                        "error": (
                            f"Memory at {current:,}/{limit:,} chars. "
                            f"Adding this entry ({len(content)} chars) would exceed the limit. "
                            f"Replace or remove existing entries first."
                        ),
                        "current_entries": entries,
                        "usage": f"{current:,}/{limit:,}",
                        "overflow_triggered": overflow_triggered,
                        "overflow_failed": overflow_failed,
                    }

                entries.append(content)
                self._set_entries(target, entries)
                self.save_to_disk(target)

            result = self._success_response(target, "Entry added.")
            if overflow_triggered:
                result["overflow_triggered"] = True
            if not overflow_ok and fallback_used:
                result["overflow_fallback"] = True
                result["overflow_warning"] = "Honcho unavailable; entries saved to local fallback storage."
            _log_memory_success(
                "memory_add_success",
                target,
                overflow_triggered=overflow_triggered,
                fallback_used=fallback_used,
            )
            return result
        except Exception as e:
            _log_memory_failure(
                "memory_add_exception",
                target,
                str(e),
                content_chars=len(content),
                overflow_triggered=overflow_triggered,
                overflow_failed=overflow_failed,
                fallback_used=fallback_used,
            )
            logger.exception("Memory add failed for %s", target)
            return {"success": False, "error": f"Critical memory add failure: {e}"}

    def _try_overflow_to_honcho(self, target: str) -> (bool, str, list):
        """Move oldest entries to Honcho until file is at or below 50% capacity.
        Returns (True, "") on success, (False, error_message) on failure."""
        try:
            import requests

            entries = self._entries_for(target)
            if len(entries) <= 1:
                return False, "Not enough entries to overflow (keep at least one)", []

            limit = self._char_limit(target)
            target_chars = int(limit * 0.50)  # Trim to 50%
            current_chars = self._char_count(target)

            if current_chars <= target_chars:
                return False, "Already under target capacity", []

            # Figure out how many oldest entries to remove to reach 50%
            entries_to_move = []
            remaining = list(entries)
            moved_chars = 0

            while len(remaining) > 1:
                test_total = len(ENTRY_DELIMITER.join(remaining))
                if test_total <= target_chars:
                    break
                # Move the oldest (first) entry
                moved = remaining.pop(0)
                entries_to_move.append(moved)
                moved_chars += len(moved)

            if not entries_to_move:
                return False, "No entries selected to move", []

            # Honcho config
            honcho_url = os.environ.get("HONCHO_API_URL", "http://localhost:8001")
            workspace_id = "memory_overflow"
            session_id = f"overflow_{target}"
            peer_id = "hermes_memory"

            # Ensure session exists (idempotent)
            requests.post(
                f"{honcho_url}/v3/workspaces/{workspace_id}/sessions",
                json={"id": session_id},
                timeout=5,
            )

            # Store all overflow entries as messages in one batch
            messages = [
                {
                    "role": "user",
                    "peer_id": peer_id,
                    "content": f"[MEMORY.{target.upper()}.md overflow] {entry}",
                }
                for entry in entries_to_move
            ]

            r = requests.post(
                f"{honcho_url}/v3/workspaces/{workspace_id}/sessions/{session_id}/messages",
                json={"messages": messages},
                timeout=30,
            )

            if r.status_code in (200, 201):
                # Update entries and save
                self._set_entries(target, remaining)
                self.save_to_disk(target)

                # Log the overflow
                from datetime import datetime
                now = datetime.now()
                log_path = get_hermes_home() / "logs" / "overflow.log"
                log_path.parent.mkdir(parents=True, exist_ok=True)
                with open(log_path, 'a') as f:
                    f.write(f"{now.strftime('%Y-%m-%d %H:%M:%S')} | {target.upper()}.md | moved {len(entries_to_move)} entries ({moved_chars} chars) to Honcho — trimmed to 50%\n")

                # Update overflow summary
                summary_path = get_hermes_home() / "logs" / "overflow_summary.json"
                try:
                    summary = {}
                    if summary_path.exists():
                        summary = json.loads(summary_path.read_text())
                    summary["total_overflows"] = summary.get("total_overflows", 0) + 1
                    summary["entries_moved"] = summary.get("entries_moved", 0) + len(entries_to_move)
                    summary["last_overflow"] = {
                        "timestamp": now.strftime("%Y-%m-%d %H:%M:%S"),
                        "target": f"{target.upper()}.md",
                        "entries": len(entries_to_move),
                        "bytes": moved_chars,
                        "dataset": f"memory_overflow_{target}",
                    }
                    summary_path.write_text(json.dumps(summary, indent=2))
                except Exception:
                    pass  # Non-critical — don't fail overflow for summary update

                return True, "", entries_to_move
            else:
                error_msg = f"HTTP {r.status_code}: {r.text[:200]}"
                from datetime import datetime
                failure_path = get_hermes_home() / "logs" / "overflow_failures.log"
                failure_path.parent.mkdir(parents=True, exist_ok=True)
                with open(failure_path, 'a') as f:
                    f.write(f"{datetime.now().isoformat()} | {target.upper()}.md | {error_msg}\n")
                return False, error_msg, []

        except Exception as e:
            error_msg = str(e)
            try:
                from datetime import datetime
                failure_path = get_hermes_home() / "logs" / "overflow_failures.log"
                failure_path.parent.mkdir(parents=True, exist_ok=True)
                with open(failure_path, 'a') as f:
                    f.write(f"{datetime.now().isoformat()} | {target.upper()}.md | {error_msg}\n")
            except Exception as e:

                logger.debug(f"_overflow_to_local_fallback error: {e}")

                pass

            return False, error_msg, []

    def _overflow_to_local_fallback(self, target: str, entries_moved: List[str], honcho_error: str) -> bool:
        """Write overflow entries to a local JSONL file as emergency backup.
        Returns True if write succeeded."""
        try:
            from datetime import datetime
            fallback_dir = get_hermes_home() / "overflow_backup"
            fallback_dir.mkdir(parents=True, exist_ok=True)
            date_str = datetime.now().strftime("%Y-%m-%d")
            fallback_path = fallback_dir / f"overflow_{date_str}.jsonl"
            
            record = {
                "timestamp": datetime.now().isoformat(),
                "target": target,
                "entries": entries_moved,
                "honcho_error": honcho_error,
            }
            with open(fallback_path, 'a') as f:
                f.write(json.dumps(record) + "\n")
            return True
        except Exception as e:
            try:
                failure_path = get_hermes_home() / "logs" / "overflow_failures.log"
                failure_path.parent.mkdir(parents=True, exist_ok=True)
                with open(failure_path, 'a') as f:
                    f.write(f"{datetime.now().isoformat()} | {target.upper()}.md | Local fallback failed: {str(e)}\n")
            except Exception as e:

                logger.debug(f"_overflow_to_local_fallback error: {e}")

                pass

            return False

    def sweep_overflow(self) -> Dict[str, Any]:
        """Proactively check both memory files and overflow any that are >90%.
        Can be called from cron or hooks without needing an add operation."""
        results = {}
        for target in ["memory", "user"]:
            path = self._path_for(target)
            if not path.exists():
                results[target] = {"status": "skipped", "reason": "file not found"}
                continue

            with self._file_lock(path):
                self._reload_target(target)
                chars = self._char_count(target)
                limit = self._char_limit(target)
                pct = chars / limit

                if pct < 0.90:
                    results[target] = {"status": "ok", "pct": round(pct * 100, 1), "action": "none needed"}
                    continue

                overflow_ok, overflow_err, entries_moved = self._try_overflow_to_honcho(target)
                if overflow_ok:
                    self._reload_target(target)
                    new_chars = self._char_count(target)
                    new_pct = round(new_chars / limit * 100, 1)
                    results[target] = {
                        "status": "overflowed",
                        "before_pct": round(pct * 100, 1),
                        "after_pct": new_pct,
                        "chars_freed": chars - new_chars,
                    }
                else:
                    results[target] = {"status": "failed", "pct": round(pct * 100, 1), "error": overflow_err}
                    # Try local fallback even though Honcho failed — preserves trimmed entries
                    fallback_ok = self._overflow_to_local_fallback(target, entries_moved, overflow_err)
                    if fallback_ok:
                        results[target]["status"] = "overflowed_fallback"
                        results[target]["fallback"] = True
                    else:
                        results[target]["status"] = "failed_no_fallback"

        return results

    def replace(self, target: str, old_text: str, new_content: str) -> Dict[str, Any]:
        """Find entry containing old_text substring, replace it with new_content."""
        old_text = old_text.strip()
        new_content = new_content.strip()
        if not old_text:
            return {"success": False, "error": "old_text cannot be empty."}
        if not new_content:
            return {"success": False, "error": "new_content cannot be empty. Use 'remove' to delete entries."}

        # Scan replacement content for injection/exfiltration
        scan_error = _scan_memory_content(new_content)
        if scan_error:
            return {"success": False, "error": scan_error}

        with self._file_lock(self._path_for(target)):
            self._reload_target(target)

            entries = self._entries_for(target)
            matches = [(i, e) for i, e in enumerate(entries) if old_text in e]

            if not matches:
                return {"success": False, "error": f"No entry matched '{old_text}'."}

            if len(matches) > 1:
                # If all matches are identical (exact duplicates), operate on the first one
                unique_texts = set(e for _, e in matches)
                if len(unique_texts) > 1:
                    previews = [e[:80] + ("..." if len(e) > 80 else "") for _, e in matches]
                    return {
                        "success": False,
                        "error": f"Multiple entries matched '{old_text}'. Be more specific.",
                        "matches": previews,
                    }
                # All identical -- safe to replace just the first

            idx = matches[0][0]
            limit = self._char_limit(target)

            # Check that replacement doesn't blow the budget
            test_entries = entries.copy()
            test_entries[idx] = new_content
            new_total = len(ENTRY_DELIMITER.join(test_entries))

            if new_total > limit:
                return {
                    "success": False,
                    "error": (
                        f"Replacement would put memory at {new_total:,}/{limit:,} chars. "
                        f"Shorten the new content or remove other entries first."
                    ),
                }

            entries[idx] = new_content
            self._set_entries(target, entries)
            self.save_to_disk(target)

        return self._success_response(target, "Entry replaced.")

    def remove(self, target: str, old_text: str) -> Dict[str, Any]:
        """Remove the entry containing old_text substring."""
        old_text = old_text.strip()
        if not old_text:
            return {"success": False, "error": "old_text cannot be empty."}

        with self._file_lock(self._path_for(target)):
            self._reload_target(target)

            entries = self._entries_for(target)
            matches = [(i, e) for i, e in enumerate(entries) if old_text in e]

            if not matches:
                return {"success": False, "error": f"No entry matched '{old_text}'."}

            if len(matches) > 1:
                # If all matches are identical (exact duplicates), remove the first one
                unique_texts = set(e for _, e in matches)
                if len(unique_texts) > 1:
                    previews = [e[:80] + ("..." if len(e) > 80 else "") for _, e in matches]
                    return {
                        "success": False,
                        "error": f"Multiple entries matched '{old_text}'. Be more specific.",
                        "matches": previews,
                    }
                # All identical -- safe to remove just the first

            idx = matches[0][0]
            entries.pop(idx)
            self._set_entries(target, entries)
            self.save_to_disk(target)

        return self._success_response(target, "Entry removed.")

    def format_for_system_prompt(self, target: str) -> Optional[str]:
        """
        Return the frozen snapshot for system prompt injection.

        This returns the state captured at load_from_disk() time, NOT the live
        state. Mid-session writes do not affect this. This keeps the system
        prompt stable across all turns, preserving the prefix cache.

        Returns None if the snapshot is empty (no entries at load time).
        """
        block = self._system_prompt_snapshot.get(target, "")
        return block if block else None

    # -- Internal helpers --

    def _success_response(self, target: str, message: str = None) -> Dict[str, Any]:
        entries = self._entries_for(target)
        current = self._char_count(target)
        limit = self._char_limit(target)
        pct = min(100, int((current / limit) * 100)) if limit > 0 else 0

        resp = {
            "success": True,
            "target": target,
            "entries": entries,
            "usage": f"{pct}% — {current:,}/{limit:,} chars",
            "entry_count": len(entries),
        }
        if message:
            resp["message"] = message
        return resp

    def _render_block(self, target: str, entries: List[str]) -> str:
        """Render a system prompt block with header and usage indicator."""
        if not entries:
            return ""

        limit = self._char_limit(target)
        content = ENTRY_DELIMITER.join(entries)
        current = len(content)
        pct = min(100, int((current / limit) * 100)) if limit > 0 else 0

        if target == "user":
            header = f"USER PROFILE (who the user is) [{pct}% — {current:,}/{limit:,} chars]"
        else:
            header = f"MEMORY (your personal notes) [{pct}% — {current:,}/{limit:,} chars]"

        separator = "═" * 46
        return f"{separator}\n{header}\n{separator}\n{content}"

    @staticmethod
    def _read_file(path: Path) -> List[str]:
        """Read a memory file and split into entries.

        No file locking needed: _write_file uses atomic rename, so readers
        always see either the previous complete file or the new complete file.
        """
        if not path.exists():
            return []
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, IOError):
            return []

        if not raw.strip():
            return []

        # Use ENTRY_DELIMITER for consistency with _write_file. Splitting by "§"
        # alone would incorrectly split entries that contain "§" in their content.
        entries = [e.strip() for e in raw.split(ENTRY_DELIMITER)]
        return [e for e in entries if e]

    @staticmethod
    def _write_file(path: Path, entries: List[str]):
        """Write entries to a memory file using atomic temp-file + rename.

        Previous implementation used open("w") + flock, but "w" truncates the
        file *before* the lock is acquired, creating a race window where
        concurrent readers see an empty file. Atomic rename avoids this:
        readers always see either the old complete file or the new one.
        """
        content = ENTRY_DELIMITER.join(entries) if entries else ""
        try:
            # Write to temp file in same directory (same filesystem for atomic rename)
            fd, tmp_path = tempfile.mkstemp(
                dir=str(path.parent), suffix=".tmp", prefix=".mem_"
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(content)
                    f.flush()
                    os.fsync(f.fileno())
                atomic_replace(tmp_path, path)
            except BaseException:
                # Clean up temp file on any failure
                try:
                    os.unlink(tmp_path)
                except OSError:
                    pass
                raise
        except (OSError, IOError) as e:
            raise RuntimeError(f"Failed to write memory file {path}: {e}")


def memory_tool(
    action: str,
    target: str = "memory",
    content: str = None,
    old_text: str = None,
    store: Optional[MemoryStore] = None,
) -> str:
    """
    Single entry point for the memory tool. Dispatches to MemoryStore methods.

    Returns JSON string with results.
    """
    if store is None:
        return tool_error("Memory is not available. It may be disabled in config or this environment.", success=False)

    if target not in ("memory", "user"):
        return tool_error(f"Invalid target '{target}'. Use 'memory' or 'user'.", success=False)

    if action == "add":
        if not content:
            return tool_error("Content is required for 'add' action.", success=False)
        try:
            result = store.add(target, content)
        except Exception as e:
            _log_memory_failure("memory_tool_dispatch_exception", target, str(e), action=action)
            logger.exception("memory_tool add dispatch failed for %s", target)
            return tool_error(f"Critical memory dispatch failure: {e}", success=False)

    elif action == "replace":
        if not old_text:
            return tool_error("old_text is required for 'replace' action.", success=False)
        if not content:
            return tool_error("content is required for 'replace' action.", success=False)
        result = store.replace(target, old_text, content)

    elif action == "remove":
        if not old_text:
            return tool_error("old_text is required for 'remove' action.", success=False)
        result = store.remove(target, old_text)

    else:
        return tool_error(f"Unknown action '{action}'. Use: add, replace, remove", success=False)

    return json.dumps(result, ensure_ascii=False)


def check_memory_requirements() -> bool:
    """Memory tool has no external requirements -- always available."""
    return True


# =============================================================================
# OpenAI Function-Calling Schema
# =============================================================================

MEMORY_SCHEMA = {
    "name": "memory",
    "description": (
        "Save durable information to persistent memory that survives across sessions. "
        "Memory is injected into future turns, so keep it compact and focused on facts "
        "that will still matter later.\n\n"
        "WHEN TO SAVE (do this proactively, don't wait to be asked):\n"
        "- User corrects you or says 'remember this' / 'don't do that again'\n"
        "- User shares a preference, habit, or personal detail (name, role, timezone, coding style)\n"
        "- You discover something about the environment (OS, installed tools, project structure)\n"
        "- You learn a convention, API quirk, or workflow specific to this user's setup\n"
        "- You identify a stable fact that will be useful again in future sessions\n\n"
        "PRIORITY: User preferences and corrections > environment facts > procedural knowledge. "
        "The most valuable memory prevents the user from having to repeat themselves.\n\n"
        "Do NOT save task progress, session outcomes, completed-work logs, or temporary TODO "
        "state to memory; use session_search to recall those from past transcripts.\n"
        "If you've discovered a new way to do something, solved a problem that could be "
        "necessary later, save it as a skill with the skill tool.\n\n"
        "TWO TARGETS:\n"
        "- 'user': who the user is -- name, role, preferences, communication style, pet peeves\n"
        "- 'memory': your notes -- environment facts, project conventions, tool quirks, lessons learned\n\n"
        "ACTIONS: add (new entry), replace (update existing -- old_text identifies it), "
        "remove (delete -- old_text identifies it).\n\n"
        "SKIP: trivial/obvious info, things easily re-discovered, raw data dumps, and temporary task state."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["add", "replace", "remove"],
                "description": "The action to perform."
            },
            "target": {
                "type": "string",
                "enum": ["memory", "user"],
                "description": "Which memory store: 'memory' for personal notes, 'user' for user profile."
            },
            "content": {
                "type": "string",
                "description": "The entry content. Required for 'add' and 'replace'."
            },
            "old_text": {
                "type": "string",
                "description": "Short unique substring identifying the entry to replace or remove."
            },
        },
        "required": ["action", "target"],
    },
}


# --- Registry ---
from tools.registry import registry, tool_error

registry.register(
    name="memory",
    toolset="memory",
    schema=MEMORY_SCHEMA,
    handler=lambda args, **kw: memory_tool(
        action=args.get("action", ""),
        target=args.get("target", "memory"),
        content=args.get("content"),
        old_text=args.get("old_text"),
        store=kw.get("store")),
    check_fn=check_memory_requirements,
    emoji="🧠",
)




