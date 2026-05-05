from pathlib import Path

from agent.policy import (
    PolicyAction,
    PolicyRequest,
    PolicyResource,
    PolicySubject,
    audit_policy_decision,
    authorize_action,
    authorize_with_grant,
    consume_policy_grant,
    create_policy_grant,
    policy_grant_matches,
)


def _request(**overrides):
    data = {
        "subject": PolicySubject(origin="user", platform="telegram"),
        "action": PolicyAction(
            name="gateway.command.status",
            action_class="safe_read",
            resource_type="session",
        ),
        "resource": PolicyResource(id="status", type="session"),
        "context": {},
    }
    data.update(overrides)
    return PolicyRequest(**data)


def test_policy_allows_safe_read():
    decision = authorize_action(_request())

    assert decision.allow is True
    assert decision.risk == "safe_read"
    assert decision.fail_closed is True


def test_policy_denies_unknown_action_class():
    decision = authorize_action(
        _request(action=PolicyAction(name="unknown", action_class="mystery", resource_type="gateway"))
    )

    assert decision.allow is False
    assert "unknown action class" in decision.reason


def test_policy_denies_missing_sensitive_resource():
    decision = authorize_action(
        _request(
            action=PolicyAction(name="cron.remove", action_class="destructive", resource_type="cron_job"),
            resource=PolicyResource(id="", type="cron_job"),
            audit_level="high",
        )
    )

    assert decision.allow is False
    assert decision.risk == "destructive"
    assert "missing sensitive resource" in decision.reason


def test_policy_denies_missing_action_name_and_resource_type_metadata():
    missing_name = authorize_action(
        _request(action=PolicyAction(name="", action_class="safe_read", resource_type="session"))
    )
    missing_resource_type = authorize_action(
        _request(action=PolicyAction(name="tool.dynamic", action_class="sensitive", resource_type=""))
    )

    assert missing_name.allow is False
    assert missing_name.reason == "missing action name"
    assert missing_resource_type.allow is False
    assert missing_resource_type.reason == "missing resource type"


def test_policy_evaluation_exception_fails_closed_for_malformed_request():
    decision = authorize_action(None)  # type: ignore[arg-type]

    assert decision.allow is False
    assert decision.fail_closed is True
    assert decision.reason == "policy evaluation failed"
    assert decision.audit_level == "critical"


def test_policy_denies_unknown_audit_level():
    decision = authorize_action(_request(audit_level="mystery"))

    assert decision.allow is False
    assert decision.reason == "unknown audit level"


def test_policy_denies_model_originated_direct_user_action():
    decision = authorize_action(
        _request(
            subject=PolicySubject(origin="model", platform="telegram"),
            action=PolicyAction(name="gateway.command.restart", action_class="service_control", resource_type="gateway"),
            resource=PolicyResource(id="restart", type="gateway"),
            requires_direct_user=True,
            disallow_model_origin=True,
            audit_level="critical",
        )
    )

    assert decision.allow is False
    assert decision.reason == "direct user-originated text is required"
    assert decision.audit_level == "critical"


def test_policy_denies_platform_mismatch():
    decision = authorize_action(
        _request(
            allowed_platforms=("discord",),
        )
    )

    assert decision.allow is False
    assert "platform telegram not allowed" in decision.reason


def test_audit_policy_decision_writes_jsonl(tmp_path):
    req = _request(
        action=PolicyAction(name="gateway.command.restart", action_class="service_control", resource_type="gateway"),
        resource=PolicyResource(id="restart", type="gateway"),
        audit_level="critical",
    )
    decision = authorize_action(req)

    assert audit_policy_decision(req, decision, hermes_home=tmp_path) is True
    audit_path = Path(tmp_path) / "logs" / "guardrails-audit.jsonl"
    text = audit_path.read_text()
    assert "gateway.command.restart" in text
    assert "hermes-policy-v1" in text


def test_exact_policy_grant_matches_same_subject_action_resource():
    req = _request(
        subject=PolicySubject(origin="user", platform="telegram", chat_id=1, thread_id=2, user_id=3, session_key="s"),
        action=PolicyAction(name="terminal.execute", action_class="sensitive", resource_type="command"),
        resource=PolicyResource(id="git reset --hard", type="command"),
        audit_level="high",
    )
    grant = create_policy_grant(req, ttl_seconds=60, scope="exact", now=100.0)

    assert policy_grant_matches(grant, req, now=101.0) is True
    decision = authorize_with_grant(req, grant, now=101.0)
    assert decision.allow is True
    assert decision.reason == "allowed by scoped approval grant"


def test_exact_policy_grant_rejects_different_user_or_resource():
    req = _request(
        subject=PolicySubject(origin="user", platform="telegram", chat_id=1, user_id=3, session_key="s"),
        action=PolicyAction(name="terminal.execute", action_class="sensitive", resource_type="command"),
        resource=PolicyResource(id="git reset --hard", type="command"),
        audit_level="high",
    )
    grant = create_policy_grant(req, ttl_seconds=60, scope="exact", now=100.0)
    other_user = _request(
        subject=PolicySubject(origin="user", platform="telegram", chat_id=1, user_id=4, session_key="s"),
        action=req.action,
        resource=req.resource,
        audit_level="high",
    )
    other_resource = _request(
        subject=req.subject,
        action=req.action,
        resource=PolicyResource(id="rm -rf build", type="command"),
        audit_level="high",
    )

    assert policy_grant_matches(grant, other_user, now=101.0) is False
    assert policy_grant_matches(grant, other_resource, now=101.0) is False
    assert authorize_with_grant(other_user, grant, now=101.0).allow is False


def test_policy_grant_expires_and_consumes_once():
    req = _request(
        action=PolicyAction(name="terminal.execute", action_class="sensitive", resource_type="command"),
        resource=PolicyResource(id="git reset --hard", type="command"),
        audit_level="high",
    )
    grant = create_policy_grant(req, ttl_seconds=10, max_uses=1, now=100.0)

    assert policy_grant_matches(grant, req, now=111.0) is False
    consumed = consume_policy_grant(grant, req, now=101.0)
    assert consumed is not None
    assert consumed.uses == 1
    assert policy_grant_matches(consumed, req, now=102.0) is False


def test_service_control_grants_must_be_exact_one_use():
    req = _request(
        action=PolicyAction(name="gateway.restart", action_class="service_control", resource_type="gateway"),
        resource=PolicyResource(id="hermes-gateway.service", type="gateway"),
        audit_level="critical",
    )

    try:
        create_policy_grant(req, ttl_seconds=60, max_uses=2, scope="session", now=100.0)
    except ValueError as exc:
        assert "service-control grants must be exact and one-use" in str(exc)
    else:
        raise AssertionError("service-control session grant should be rejected")

    grant = create_policy_grant(req, ttl_seconds=60, max_uses=1, scope="exact", now=100.0)
    assert policy_grant_matches(grant, req, now=101.0) is True
