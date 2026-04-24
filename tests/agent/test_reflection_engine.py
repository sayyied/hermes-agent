import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import agent.reflection_engine as reflection_engine


@pytest.mark.asyncio
async def test_reflect_on_task_uses_task_based_auxiliary_routing(monkeypatch):
    captured = {}

    async def fake_async_call_llm(*, task=None, provider=None, model=None, messages=None, temperature=None, max_tokens=None, **kwargs):
        captured.update(
            {
                "task": task,
                "provider": provider,
                "model": model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "messages": messages,
            }
        )
        return object()

    async def fake_store(self, reflection, user_message):
        return True

    monkeypatch.setattr(reflection_engine, "async_call_llm", fake_async_call_llm)
    monkeypatch.setattr(
        reflection_engine,
        "extract_content_or_reasoning",
        lambda response: (
            '{'
            '"task_summary":"Reflection route test",'
            '"what_went_wrong":[],'
            '"what_worked":["Used task config"],'
            '"user_frustration":null,'
            '"skill_candidate":false,'
            '"skills_used":[],'
            '"memory_priority":"low",'
            '"success":true,'
            '"success_confidence":0.95,'
            '"error_rate":0.0,'
            '"tool_calls":["todo"]'
            '}'
        ),
    )
    monkeypatch.setattr(reflection_engine.ReflectionEngine, "_store_reflection", fake_store)

    engine = reflection_engine.ReflectionEngine(store_reflections=True)
    result = await engine.reflect_on_task(
        user_message="test user message",
        final_response="test final response",
        tool_calls=[{"name": "todo"}],
        success=True,
        error_message=None,
    )

    assert captured["task"] == "reflection_analysis"
    assert captured["provider"] is None
    assert captured["model"] is None
    assert captured["max_tokens"] == engine.max_reflection_tokens
    assert result.task_summary == "Reflection route test"


def test_get_reflection_engine_reads_learning_config(monkeypatch):
    reflection_engine.reset_reflection_engine()
    monkeypatch.setattr(
        reflection_engine,
        "load_config",
        lambda: {
            "learning": {
                "reflection_min_iterations": 9,
                "reflection_max_tokens": 321,
                "auto_reflect": False,
            }
        },
    )

    engine = reflection_engine.get_reflection_engine()

    assert engine.min_iterations == 9
    assert engine.max_reflection_tokens == 321
    assert engine.store_reflections is False
    assert engine.auxiliary_task == "reflection_analysis"

    reflection_engine.reset_reflection_engine()


def test_store_reflection_file_uses_profile_home(monkeypatch, tmp_path):
    profile_home = tmp_path / "profile-home"
    monkeypatch.setattr(reflection_engine, "get_hermes_home", lambda: str(profile_home))

    engine = reflection_engine.ReflectionEngine()
    reflection = reflection_engine.ReflectionResult(
        reflection_id="refl_test1234",
        task_summary="Store reflection path test",
        what_went_wrong=[],
        what_worked=["File backup path resolved"],
        user_frustration=None,
        skill_candidate=False,
        memory_priority="low",
        raw_reflection="{}",
        success=True,
        success_confidence=1.0,
        error_rate=0.0,
        tool_calls=["todo"],
        skills_used=[],
    )

    assert engine._store_reflection_file(reflection) is True

    saved_path = profile_home / "learning" / "reflections" / "refl_test1234.json"
    assert saved_path.exists()


@pytest.mark.asyncio
async def test_reflection_health_file_records_success_and_store_results(monkeypatch, tmp_path):
    profile_home = tmp_path / "profile-home"
    monkeypatch.setattr(reflection_engine, "get_hermes_home", lambda: str(profile_home))
    reflection_engine.reset_reflection_engine()

    async def fake_async_call_llm(**kwargs):
        return object()

    async def fake_store_honcho(self, reflection, user_message, importance):
        return True

    monkeypatch.setattr(reflection_engine, "async_call_llm", fake_async_call_llm)
    monkeypatch.setattr(
        reflection_engine,
        "extract_content_or_reasoning",
        lambda response: (
            '{'
            '"task_summary":"Health success test",'
            '"what_went_wrong":[],'
            '"what_worked":["stored"],'
            '"user_frustration":null,'
            '"skill_candidate":false,'
            '"skills_used":[],'
            '"memory_priority":"low",'
            '"success":true,'
            '"success_confidence":0.9,'
            '"error_rate":0.0,'
            '"tool_calls":[]'
            '}'
        ),
    )
    monkeypatch.setattr(reflection_engine.ReflectionEngine, "_store_reflection_honcho", fake_store_honcho)

    engine = reflection_engine.ReflectionEngine(store_reflections=True)
    await engine.reflect_on_task(
        user_message="health user message",
        final_response="health final response",
        tool_calls=[],
        success=True,
    )

    health_path = profile_home / "logs" / "reflection_health.json"
    data = __import__("json").loads(health_path.read_text())
    assert data["attempts_total"] == 1
    assert data["successes_total"] == 1
    assert data["store_honcho_success_total"] == 1
    assert data["store_file_success_total"] == 1
    assert data["last_store_honcho_ok"] is True
    assert data["last_store_file_ok"] is True


@pytest.mark.asyncio
async def test_reflection_health_file_records_failures(monkeypatch, tmp_path):
    profile_home = tmp_path / "profile-home"
    monkeypatch.setattr(reflection_engine, "get_hermes_home", lambda: str(profile_home))
    reflection_engine.reset_reflection_engine()

    async def fake_async_call_llm(**kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(reflection_engine, "async_call_llm", fake_async_call_llm)
    monkeypatch.setattr(reflection_engine, "extract_content_or_reasoning", lambda response: "")

    engine = reflection_engine.ReflectionEngine(store_reflections=False)
    with pytest.raises(RuntimeError, match="Reflection failed after"):
        await engine.reflect_on_task(
            user_message="health user message",
            final_response="health final response",
            tool_calls=[],
            success=False,
            max_retries=1,
        )

    health_path = profile_home / "logs" / "reflection_health.json"
    data = __import__("json").loads(health_path.read_text())
    assert data["attempts_total"] == 1
    assert data["failures_total"] == 1
    assert "boom" in data["last_error"]
