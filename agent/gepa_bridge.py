"""
GEPA Bridge — Connects ALS to hermes-agent-self-evolution.

Routes ALS skill candidates through GEPA optimization.
Transforms Honcho reflections into GEPA eval datasets.
Deploys optimized skills back into the system.

Usage:
    from agent.gepa_bridge import queue_skill_for_evolution, run_evolution_batch

    # Queue a skill candidate from a reflection
    queue_skill_for_evolution(reflection)

    # Run batch evolution (called by cron)
    results = run_evolution_batch(max_candidates=3, budget_cents=500)
"""

import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

HERMES_ROOT = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
HERMES_AGENT = Path.home() / ".hermes" / "hermes-agent"
GEPA_REPO = Path.home() / "hermes-agent-self-evolution"
EVOLUTION_QUEUE = HERMES_ROOT / "learning" / "evolution_queue"
EVOLUTION_RESULTS = HERMES_ROOT / "learning" / "evolution_results"
HONCHO_URL = os.environ.get("HONCHO_API_URL", "http://localhost:8001")


def _ensure_dirs():
    """Ensure required directories exist."""
    EVOLUTION_QUEUE.mkdir(parents=True, exist_ok=True)
    EVOLUTION_RESULTS.mkdir(parents=True, exist_ok=True)


def queue_skill_for_evolution(reflection: Dict[str, Any]) -> Optional[str]:
    """Queue a skill candidate from an ALS reflection for GEPA optimization.

    Args:
        reflection: The reflection dict with task_summary, what_worked, tool_calls, etc.

    Returns:
        Queue entry ID or None if not eligible.
    """
    _ensure_dirs()

    if not reflection.get("skill_candidate"):
        return None

    # Extract key info
    summary = reflection.get("task_summary", "")[:200]
    what_worked = reflection.get("what_worked", [])
    tool_calls = reflection.get("tool_calls", [])
    timestamp = reflection.get("timestamp", datetime.now().isoformat())

    # Match skills_used against real skill directories
    skills_used = reflection.get("skills_used", [])
    skill_name = None
    existing_skill = None

    if skills_used:
        for candidate_name in skills_used:
            found = _find_existing_skill(candidate_name)
            if found:
                skill_name = candidate_name
                existing_skill = found
                break

    if not skill_name:
        # No real skill matched — can't evolve what doesn't exist
        logger.debug(f"Skipping evolution queue — no matching skill from skills_used={skills_used}")
        return None

    entry = {
        "id": f"evo_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{skill_name}",
        "skill_name": skill_name,
        "summary": summary,
        "what_worked": what_worked,
        "tool_calls": [t.get("name", str(t)) if isinstance(t, dict) else str(t) for t in tool_calls[:5]],
        "existing_skill": existing_skill,
        "queued_at": timestamp,
        "status": "queued",
    }

    # Save to queue
    queue_file = EVOLUTION_QUEUE / f"{entry['id']}.json"
    queue_file.write_text(json.dumps(entry, indent=2))
    logger.info(f"Queued skill for evolution: {skill_name} ({entry['id']})")

    return entry["id"]


def _find_existing_skill(skill_name: str) -> Optional[str]:
    """Check if a skill with this name already exists."""
    skills_dir = HERMES_AGENT / "skills"
    for skill_md in skills_dir.rglob("SKILL.md"):
        try:
            content = skill_md.read_text()[:500]
            if f"name: {skill_name}" in content or f'name: "{skill_name}"' in content:
                return str(skill_md)
            if skill_md.parent.name == skill_name:
                return str(skill_md)
        except Exception:
            continue
    return None


def get_queued_candidates() -> List[Dict[str, Any]]:
    """Get all queued evolution candidates."""
    _ensure_dirs()
    candidates = []

    for f in sorted(EVOLUTION_QUEUE.glob("evo_*.json")):
        try:
            entry = json.loads(f.read_text())
            if entry.get("status") == "queued":
                candidates.append(entry)
        except Exception:
            continue

    return candidates


def _get_thermal_vault():
    """Lazy load thermal vault."""
    try:
        from agent.thermal_mass import get_thermal_vault
        return get_thermal_vault()
    except Exception:
        return None


def run_evolution_batch(
    max_candidates: int = 3,
    iterations: int = 5,
    optimizer_model: str = "openrouter/google/gemini-2.5-flash-lite",
    eval_model: str = "openrouter/google/gemini-2.5-flash-lite",
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Run GEPA optimization on queued skill candidates.

    Uses thermal vault to prioritize hot signals and check if
    clusters have accumulated sufficient thermal mass before evolving.

    Args:
        max_candidates: Maximum number of skills to evolve in one batch.
        iterations: GEPA optimization iterations per skill.
        optimizer_model: Model for GEPA reflections.
        eval_model: Model for LLM-as-judge scoring.
        dry_run: If True, only report what would be done.

    Returns:
        Batch results dict.
    """
    _ensure_dirs()
    candidates = get_queued_candidates()

    if not candidates:
        # Check if thermal vault has triggered clusters even without queue
        vault = _get_thermal_vault()
        if vault:
            triggered = vault.get_triggered_clusters()
            if triggered:
                return {
                    "status": "thermal_ready",
                    "message": f"{len(triggered)} thermal clusters triggered but no candidates queued",
                    "triggered_topics": [t[0] for t in triggered[:5]],
                }
        return {"status": "empty", "message": "No candidates queued for evolution"}

    # Thermal vault: sort candidates by thermal weight
    vault = _get_thermal_vault()
    thermal_info = {}
    if vault:
        snapshot = vault.thermal_snapshot()
        thermal_info = {
            "hot_signals": snapshot["temperature_distribution"]["hot"],
            "warm_signals": snapshot["temperature_distribution"]["warm"],
            "triggered_clusters": len(snapshot["triggered_clusters"]),
        }
        # Sort candidates: prefer those with higher thermal mass
        def thermal_score(candidate):
            skill_name = candidate.get("skill_name", "")
            # Check if any hot signals relate to this skill
            hot = vault.get_hot_signals(limit=50)
            matches = [s for s in hot if skill_name.replace("-", " ") in s.content.lower()]
            if matches:
                return max(s.current_weight() for s in matches)
            return 0.0
        candidates.sort(key=thermal_score, reverse=True)

    # Take the top N candidates
    batch = candidates[:max_candidates]
    results = {
        "started_at": datetime.now().isoformat(),
        "candidates_processed": len(batch),
        "results": [],
        "errors": [],
        "thermal_info": thermal_info,
    }

    for candidate in batch:
        skill_name = candidate["skill_name"]
        entry_id = candidate["id"]
        logger.info(f"Evolving skill: {skill_name} ({entry_id})")

        # Safety check: verify skill actually exists before launching subprocess
        if not candidate.get("existing_skill"):
            if not _find_existing_skill(skill_name):
                results["results"].append({
                    "skill": skill_name,
                    "entry_id": entry_id,
                    "status": "skipped",
                    "error": f"Skill '{skill_name}' not found — skipping",
                })
                _update_queue_status(entry_id, "failed")
                results["errors"].append(f"{skill_name}: skill not found (skipped)")
                continue

        try:
            if dry_run:
                results["results"].append({
                    "skill": skill_name,
                    "entry_id": entry_id,
                    "status": "dry_run",
                    "message": f"Would evolve {skill_name} with {iterations} iterations",
                })
            else:
                # Set up environment for evolution
                env = os.environ.copy()
                env["HERMES_AGENT_REPO"] = str(HERMES_AGENT)
                env["PYTHONPATH"] = str(GEPA_REPO)

                # Run GEPA evolution from the self-evolution repo
                eval_source = "sessiondb" if candidate.get("existing_skill") else "synthetic"
                cmd = [
                    sys.executable, "-m", "evolution.skills.evolve_skill",
                    "--skill", skill_name,
                    "--iterations", str(iterations),
                    "--eval-source", eval_source,
                    "--optimizer-model", optimizer_model,
                    "--eval-model", eval_model,
                    "--runtime-mode", "hermes",
                    "--hermes-repo", str(HERMES_AGENT),
                ]

                run_started_ts = time.time()
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=600,  # 10 minute timeout per skill
                    env=env,
                    cwd=str(GEPA_REPO),
                )

                if result.returncode == 0:
                    # GEPA may exit 0 even when the evolved skill fails validation,
                    # or when it produces an unchanged artifact.
                    output_base = GEPA_REPO / "output" / skill_name
                    valid_dirs = []
                    latest = None
                    if output_base.exists():
                        valid_dirs = [
                            d for d in output_base.iterdir()
                            if d.is_dir()
                            and (d / "evolved_skill.md").exists()
                            and (d / "baseline_skill.md").exists()
                            and d.stat().st_mtime >= (run_started_ts - 2)
                        ]
                        valid_dirs.sort(key=lambda d: d.stat().st_mtime, reverse=True)
                        if valid_dirs:
                            latest = valid_dirs[0]

                    not_improved_output = (
                        "did not produce a deployable" in (result.stdout or "")
                        or "evolved_REJECTED" in (result.stdout or "")
                        or "no evolved_skill.md was emitted" in (result.stdout or "")
                    )
                    failed_constraints = "FAILED constraints" in (result.stdout or "") or (not valid_dirs and not not_improved_output)
                    unchanged_output = (
                        "not a genuine" in (result.stdout or "")
                        or "unchanged variant" in (result.stdout or "")
                        or "exported skill text is unchanged" in (result.stdout or "")
                    )
                    deployable_output = False
                    deploy_rejection_reason = "no deployable output directory"
                    if latest is not None:
                        deployable_output, deploy_rejection_reason = _is_deployable_output_dir(latest)
                        try:
                            unchanged_output = unchanged_output or (
                                (latest / "evolved_skill.md").read_text() == (latest / "baseline_skill.md").read_text()
                            )
                        except Exception:
                            pass

                    if failed_constraints and not unchanged_output:
                        results["results"].append({
                            "skill": skill_name,
                            "entry_id": entry_id,
                            "status": "failed_constraints",
                            "output": result.stdout[-2000:],
                        })
                        _update_queue_status(entry_id, "failed")
                        logger.info(f"GEPA produced no deployable evolved skill for {skill_name}; marking as failed_constraints")
                    elif unchanged_output:
                        results["results"].append({
                            "skill": skill_name,
                            "entry_id": entry_id,
                            "status": "unchanged",
                            "output": result.stdout[-2000:],
                        })
                        _update_queue_status(entry_id, "failed")
                        logger.info(f"GEPA output for {skill_name} was unchanged; skipping deploy and marking as unchanged")
                    elif not_improved_output or not deployable_output:
                        results["results"].append({
                            "skill": skill_name,
                            "entry_id": entry_id,
                            "status": "not_improved",
                            "reason": deploy_rejection_reason,
                            "output": result.stdout[-2000:],
                        })
                        _update_queue_status(entry_id, "failed")
                        logger.info(f"GEPA output for {skill_name} was not deployable: {deploy_rejection_reason}")
                    else:
                        results["results"].append({
                            "skill": skill_name,
                            "entry_id": entry_id,
                            "status": "evolved",
                            "output": result.stdout[-2000:],  # Last 2K chars
                        })
                        # Mark as completed
                        _update_queue_status(entry_id, "completed")

                        # Deploy evolved skill immediately, but only from a valid successful output dir
                        deploy_result = deploy_evolved_skill(skill_name, latest)
                        if deploy_result.get("success"):
                            logger.info(f"Deployed evolved skill '{skill_name}' to {deploy_result['profiles_deployed']}")
                        else:
                            logger.warning(f"Deploy failed for {skill_name}: {deploy_result.get('error')}")
                else:
                    # Combine stderr + stdout for full error context
                    # (Rich console errors go to stdout, not stderr)
                    error_text = (result.stderr or "") + (result.stdout or "")
                    error_text = error_text.strip()[-1000:]
                    results["results"].append({
                        "skill": skill_name,
                        "entry_id": entry_id,
                        "status": "failed",
                        "error": error_text,
                    })
                    _update_queue_status(entry_id, "failed")
                    results["errors"].append(f"{skill_name}: {error_text[-200:]}")

        except subprocess.TimeoutExpired:
            results["results"].append({
                "skill": skill_name,
                "entry_id": entry_id,
                "status": "timeout",
                "error": "Evolution timed out after 600s",
            })
            results["errors"].append(f"{skill_name}: timeout")
        except Exception as e:
            results["results"].append({
                "skill": skill_name,
                "entry_id": entry_id,
                "status": "error",
                "error": str(e),
            })
            results["errors"].append(f"{skill_name}: {e}")

    results["completed_at"] = datetime.now().isoformat()

    # Run thermal consolidation after batch
    vault = _get_thermal_vault()
    if vault:
        consolidation = vault.consolidate()
        results["thermal_consolidation"] = {
            "status": consolidation["status"],
            "pruned": consolidation.get("pruned_count", 0),
            "remaining": consolidation.get("after_count", 0),
            "triggered": consolidation.get("triggered", 0),
        }

    # Save batch results
    result_file = EVOLUTION_RESULTS / f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    result_file.write_text(json.dumps(results, indent=2))

    return results


def _is_deployable_output_dir(output_dir: Path) -> tuple[bool, str]:
    """Validate the self-evolution deploy contract for an output directory."""
    if output_dir is None:
        return False, "missing output directory"
    evolved_md = output_dir / "evolved_skill.md"
    baseline_md = output_dir / "baseline_skill.md"
    metrics_path = output_dir / "metrics.json"
    if not evolved_md.exists() or not baseline_md.exists():
        return False, "missing deployable evolved_skill.md/baseline_skill.md pair"
    try:
        if evolved_md.read_text() == baseline_md.read_text():
            return False, "evolved skill is byte-for-byte unchanged"
    except Exception as exc:
        return False, f"could not compare artifacts: {exc}"
    if not metrics_path.exists():
        return False, "missing metrics.json"
    try:
        metrics = json.loads(metrics_path.read_text())
    except Exception as exc:
        return False, f"invalid metrics.json: {exc}"
    if not metrics.get("constraints_passed"):
        return False, "constraints did not pass"
    if metrics.get("deployable") is False:
        return False, metrics.get("rejection_reason") or "metrics marked candidate non-deployable"
    improvement = metrics.get("improvement")
    min_improvement = metrics.get("min_deployable_improvement", 0.0)
    if improvement is None:
        return False, "metrics missing adjusted improvement"
    try:
        if float(improvement) < float(min_improvement):
            return False, f"improvement {float(improvement):+.3f} below threshold {float(min_improvement):+.3f}"
    except Exception as exc:
        return False, f"invalid improvement metrics: {exc}"
    return True, "deployable"


def _update_queue_status(entry_id: str, status: str):
    """Update the status of a queued entry."""
    queue_file = EVOLUTION_QUEUE / f"{entry_id}.json"
    if queue_file.exists():
        entry = json.loads(queue_file.read_text())
        entry["status"] = status
        entry["updated_at"] = datetime.now().isoformat()
        queue_file.write_text(json.dumps(entry, indent=2))


def get_evolution_stats() -> Dict[str, Any]:
    """Get evolution statistics."""
    _ensure_dirs()

    queued = len(get_queued_candidates())
    completed = len(list(EVOLUTION_QUEUE.glob("evo_*.json"))) - queued
    batch_results = len(list(EVOLUTION_RESULTS.glob("batch_*.json")))

    return {
        "queued": queued,
        "completed": completed,
        "batches_run": batch_results,
        "queue_dir": str(EVOLUTION_QUEUE),
        "results_dir": str(EVOLUTION_RESULTS),
    }


def deploy_evolved_skill(skill_name: str, source_output_dir: Path) -> Dict[str, Any]:
    """Deploy evolved skill from GEPA output to central and all profile skills dirs.

    Args:
        skill_name: Name of the skill.
        source_output_dir: Path to the GEPA output directory (contains evolved_skill.md).

    Returns:
        Deployment result dict.
    """
    _ensure_dirs()

    evolved_md = source_output_dir / "evolved_skill.md"
    if not evolved_md.exists():
        return {"success": False, "error": f"evolved_skill.md not found in {source_output_dir}"}

    evolved_content = evolved_md.read_text()

    # Deploy to central skills directory first
    central_skill_dir = HERMES_ROOT / "skills" / skill_name
    central_skill_dir.mkdir(parents=True, exist_ok=True)
    (central_skill_dir / "SKILL.md").write_text(evolved_content)
    logger.info(f"Deployed evolved skill to central: {central_skill_dir / 'SKILL.md'}")

    # Deploy to all known profile skill directories
    profiles_root = HERMES_ROOT / "profiles"
    deployed_profiles = []
    profile_dirs = sorted(profiles_root.iterdir()) if profiles_root.exists() else []
    for profile_dir in profile_dirs:
        if not profile_dir.is_dir():
            continue
        if not (profile_dir / "config.yaml").exists():
            logger.debug(f"Skipping non-profile directory during skill deploy: {profile_dir}")
            continue
        profile_skill_dir = profile_dir / "skills" / skill_name
        profile_skill_dir.mkdir(parents=True, exist_ok=True)
        (profile_skill_dir / "SKILL.md").write_text(evolved_content)
        deployed_profiles.append(profile_dir.name)
        logger.info(f"Deployed evolved skill to profile: {profile_dir.name}")

    return {
        "success": True,
        "skill": skill_name,
        "central": str(central_skill_dir),
        "profiles_deployed": deployed_profiles,
    }


def sync_new_skills_to_gepa():
    """Sync newly created skills from ~/.hermes/skills to hermes-agent/skills so GEPA can find them."""
    src_dir = HERMES_ROOT / "skills"
    dst_dir = HERMES_AGENT / "skills"
    synced = 0

    if not src_dir.exists():
        return 0

    for skill_md in src_dir.rglob("SKILL.md"):
        rel = skill_md.relative_to(src_dir)
        dst = dst_dir / rel

        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            import shutil
            shutil.copy2(skill_md, dst)
            synced += 1
            logger.info(f"Synced skill to GEPA: {rel}")

    return synced
