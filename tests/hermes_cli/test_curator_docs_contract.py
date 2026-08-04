"""Localized Curator documentation must preserve the fail-closed contract."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES = {
    "en": ROOT / "website/docs/user-guide/features/curator.md",
    "zh-Hans": ROOT / "website/i18n/zh-Hans/docusaurus-plugin-content-docs/current/user-guide/features/curator.md",
}


def test_all_tracked_curator_feature_locales_describe_fail_closed_contract():
    assert all(path.is_file() for path in PAGES.values())
    en = PAGES["en"].read_text().lower()
    for phrase in (
        "disabled by default", "read-only audit", "approval plan",
        "exactly one existing raw usage", "plan generation only",
        "archive execution is disabled",
    ):
        assert phrase in en
    zh = PAGES["zh-Hans"].read_text()
    for phrase in ("默认禁用", "只读审计", "审批计划", "恰好一个现有原始用量", "只生成计划", "归档执行被禁用"):
        assert phrase in zh


def test_cli_references_do_not_restore_legacy_automatic_mutation_claims():
    paths = [
        ROOT / "website/docs/reference/cli-commands.md",
        ROOT / "website/i18n/zh-Hans/docusaurus-plugin-content-docs/current/reference/cli-commands.md",
    ]
    joined = "\n".join(path.read_text().lower() for path in paths)
    for stale in ("auxiliary-model background task", "archives genuinely obsolete", "辅助模型后台任务"):
        assert stale not in joined
    assert "archive execution is disabled" in joined
    assert "归档执行被禁用" in joined
